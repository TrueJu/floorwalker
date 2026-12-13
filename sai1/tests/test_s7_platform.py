# S7 platform: settings, lock files, container image, index build and CI.
from __future__ import annotations

import json
import re

from conftest import SAI1_DIR, TMP


def _settings_read_by_the_code() -> set[str]:
    names = set()
    for path in [SAI1_DIR / "app.py", *(SAI1_DIR / "rag").rglob("*.py")]:
        text = path.read_text(encoding="utf-8")
        pattern = r'(?:getenv|_env_flag|_path|environ\.get)\(\s*"([A-Z][A-Z0-9_]+)"'
        names |= set(re.findall(pattern, text))
    return names


def test_settings_documented_in_env_example():
    example = (SAI1_DIR / ".env.example").read_text(encoding="utf-8")
    missing = sorted(n for n in _settings_read_by_the_code() if n not in example)
    assert not missing, f"not in .env.example: {missing}"


def test_env_example_has_no_unused_settings():
    example = (SAI1_DIR / ".env.example").read_text(encoding="utf-8")
    listed = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", example, re.M))
    # OPENAI_API_KEY is read by the OpenAI library itself
    stray = sorted(listed - _settings_read_by_the_code() - {"OPENAI_API_KEY"})
    assert not stray, f"in .env.example but not read by the code: {stray}"


def test_env_example_has_no_secret():
    for line in (SAI1_DIR / ".env.example").read_text(encoding="utf-8").splitlines():
        if re.match(r"\s*#?\s*\w*API_KEY\s*=", line):
            value = line.split("=", 1)[1].strip()
            assert value in ("", "your_anthropic_key_here", "your_openai_key_here")


def test_secrets_and_runtime_data_gitignored():
    ignored = (SAI1_DIR / ".gitignore").read_text(encoding="utf-8").split()
    for pattern in (".env", "data/chroma_db/", "data/feedback/", "data/logs/", "data/handover/",
                    "data/eval/"):
        assert pattern in ignored


def _names(text: str) -> list[str]:
    lines = (line.split("#")[0].strip() for line in text.splitlines())
    names = (re.split(r"[=<>;\s\[]", line)[0] for line in lines if line and line[0] != "-")
    return [name.lower() for name in names]


def test_direct_dependencies_pinned():
    pins = {}
    for line in (SAI1_DIR / "requirements-dev.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)==(\S+)", line)
        if m:
            pins[m.group(1).lower()] = m.group(2)
    direct = _names((SAI1_DIR / "requirements.in").read_text(encoding="utf-8")) + ["pytest"]
    assert direct and all(name in pins for name in direct), [n for n in direct if n not in pins]


def test_linux_only_wheels_have_platform_marker():
    # otherwise pip fails on Windows and macOS
    lock = (SAI1_DIR / "requirements.txt").read_text(encoding="utf-8")
    for line in lock.splitlines():
        if line.startswith(("nvidia-", "triton==")):
            assert "sys_platform == 'linux'" in line, line


def _pins(lock: str) -> dict[str, set[str]]:
    # a set because a package can have one line per platform
    pins: dict[str, set[str]] = {}
    for line in (SAI1_DIR / lock).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)==(\S+)", line)
        if m:
            pins.setdefault(m.group(1).lower(), set()).add(m.group(2))
    return pins


def test_cpu_lock_matches_main_lock_without_cuda():
    # the image installs requirements-cpu.txt; only torch may differ (+cpu build)
    main, cpu = _pins("requirements.txt"), _pins("requirements-cpu.txt")
    cuda = {name for name in main if name.startswith(("nvidia-", "cuda-")) or name == "triton"}
    assert cuda and set(cpu) == set(main) - cuda
    assert any(version.endswith("+cpu") for version in cpu["torch"])
    assert {version.removesuffix("+cpu") for version in cpu.pop("torch")} == main.pop("torch")
    assert all(cpu[name] == main[name] for name in cpu)


def test_container_unprivileged_no_secrets_or_data():
    import yaml

    dockerfile = (SAI1_DIR / "Dockerfile").read_text(encoding="utf-8")
    users = re.findall(r"^USER\s+(\S+)", dockerfile, re.M)
    assert users and users[-1] not in ("root", "0")
    assert "requirements-cpu.txt" in dockerfile
    assert "API_KEY" not in dockerfile and "PASSWORD" not in dockerfile

    # .dockerignore denies everything, then allows single paths: never all of sai1/,
    # its .env or its data/
    lines = (SAI1_DIR.parent / ".dockerignore").read_text(encoding="utf-8").splitlines()
    rules = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    allowed = [rule[1:].rstrip("/") for rule in rules if rule.startswith("!")]
    assert rules[0] == "*" and "sai1/requirements-cpu.txt" in allowed
    assert all(path.startswith(("sai1/", "Hypercare_Pack_B_v2.0")) for path in allowed)
    assert not any(path.startswith(("sai1/.", "sai1/data")) or "*" in path for path in allowed)

    compose = yaml.safe_load((SAI1_DIR / "compose.yaml").read_text(encoding="utf-8"))
    app = compose["services"]["app"]
    assert app["ports"] == ["127.0.0.1:7860:3000"]      # the proxy on the host only
    assert [v.split(":")[1] for v in app["volumes"]] == ["/app/sai1/data"]
    assert app["env_file"] == ".env" and "environment" not in app
    assert "/api/health" in " ".join(app["healthcheck"]["test"])


def test_image_holds_pinned_model_and_index():
    from rag import config

    dockerfile = (SAI1_DIR / "Dockerfile").read_text(encoding="utf-8")
    args = dict(re.findall(r"^ARG (EMBED_MODEL\w*)=(\S+)", dockerfile, re.M))
    assert args == {"EMBED_MODEL": config.EMBED_MODEL_NAME,
                    "EMBED_MODEL_REVISION": config.EMBED_MODEL_REVISION}
    env = dict(re.findall(r"\b(HF_HUB_OFFLINE|RAG_RERANK|RAG_WARM_UP|RAG_CHROMA_PATH)=(\S+)",
                          dockerfile))
    assert env == {"HF_HUB_OFFLINE": "1", "RAG_RERANK": "0", "RAG_WARM_UP": "1",
                   "RAG_CHROMA_PATH": "/app/index/chroma_db"}
    # the model below the code, so an update of the code keeps its layer
    assert (dockerfile.index("HuggingFaceEmbedding(") < dockerfile.index("COPY sai1/rag/")
            < dockerfile.index("RUN python -m rag.build_index"))
    assert "--port\", \"3000\"" in dockerfile and "EXPOSE 3000" in dockerfile


def test_image_published_from_main_only():
    import yaml

    workflow = SAI1_DIR.parent / ".github" / "workflows" / "sai1.yml"
    steps = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]["image"]["steps"]
    pushing = [s for s in steps if "ghcr.io" in str(s.get("run", "")) + str(s.get("with", ""))
               or s.get("with", {}).get("push")]
    assert len(pushing) == 3      # the tag, the login and the push
    for step in pushing:
        assert step["if"] == "github.event_name == 'push' && github.ref == 'refs/heads/main'"
    text = workflow.read_text(encoding="utf-8")
    assert "sha-${GITHUB_SHA::7}" in text and ":latest" not in text


def test_app_writes_only_under_data():
    import os
    import subprocess
    import sys

    env = {k: v for k, v in os.environ.items() if not k.startswith("RAG_")}
    env["RAG_ENV_PATH"] = str(TMP / "no.env")
    code = ("import rag.config as c; print(*[p.relative_to(c.PROJECT_ROOT).parts[0] for p in "
            "(c.CHROMA_PATH, c.HANDOVER_PATH, c.ANSWER_LOG_PATH, c.FEEDBACK_PATH, c.EVAL_DIR)])")
    out = subprocess.run([sys.executable, "-c", code], cwd=SAI1_DIR, env=env,
                         capture_output=True, text=True, check=True).stdout
    # compose.yaml mounts a volume on data/; the image moves the index out of it
    assert set(out.split()) == {"data"}


def test_feedback_log_without_text(client, fake_llm, fake_retrieval):
    fake_retrieval(["KP-02"])
    fake_llm(["Abmelden und neu anmelden.\nSources: KP-02"])
    reply = client.post("/api/ask", json={"question": "Drucker fehlt"}).json()
    assert client.post("/api/feedback", json={"id": reply["id"], "helpful": False}).json()["ok"]

    text = (TMP / "feedback.jsonl").read_text(encoding="utf-8")
    record = json.loads(text)
    assert record["rating"] == "not helpful" and record["sources"] == ["KP-02"]
    assert set(record) == {"time", "rating", "kind", "sources", "prompt_version", "model", "pack"}
    assert "Drucker" not in text and "Abmelden" not in text


def test_models_pinned_unless_overridden():
    import os
    import subprocess
    import sys

    from rag import config

    assert config.EMBED_MODEL_REVISION == "5617a9f61b028005a4858fdac845db406aefb181"
    assert config.RERANK_MODEL_REVISION == "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
    env = {**os.environ, "EMBED_MODEL": "some/other-model"}
    code = "import rag.config as c; print(c.EMBED_MODEL_REVISION)"
    out = subprocess.run([sys.executable, "-c", code], cwd=SAI1_DIR, env=env,
                         capture_output=True, text=True, check=True).stdout
    assert out.strip() == "None"   # the pinned hash belongs to bge-m3 only


def test_reranker_pinned_snapshot_no_remote_code(monkeypatch):
    import huggingface_hub

    import rag.pipeline as pipeline

    seen = {}

    class FakeRerank:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    def fake_snapshot(repo, revision=None, allow_patterns=None):
        seen["snapshot"] = (repo, revision, tuple(allow_patterns))
        return "/models/reranker-snapshot"

    monkeypatch.setattr(pipeline, "SentenceTransformerRerank", FakeRerank)
    monkeypatch.setattr(huggingface_hub, "snapshot_download", fake_snapshot)
    pipeline._reranker.cache_clear()
    pipeline._reranker()
    pipeline._reranker.cache_clear()
    assert seen["model"] == "/models/reranker-snapshot" and seen["trust_remote_code"] is False
    assert seen["snapshot"][1] == "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
    assert "*.safetensors" in seen["snapshot"][2]


def test_failed_download_keeps_old_index(monkeypatch, capsys):
    import sys

    import chromadb
    from llama_index.core.embeddings import MockEmbedding

    import rag.build_index as build_index
    from rag.config import CHROMA_PATH, COLLECTION_NAME

    monkeypatch.setattr(build_index, "get_embed_model", lambda: MockEmbedding(embed_dim=8))
    monkeypatch.setattr(sys, "argv", ["build_index", "--rebuild"])
    assert build_index.main() == 0            # a working index first

    def offline():
        raise OSError("403 Forbidden")

    monkeypatch.setattr(build_index, "get_embed_model", offline)
    assert build_index.main() == 2            # the rebuild fails at the download
    err = capsys.readouterr().err
    assert "Could not load the model BAAI/bge-m3 at revision 5617a9f61b02 (OSError)" in err
    assert "Traceback" not in err
    collection = chromadb.PersistentClient(path=str(CHROMA_PATH)).get_collection(COLLECTION_NAME)
    assert collection.count() == 53           # the old index is still there


def test_index_build_fetches_reranker(monkeypatch, capsys):
    import sys

    from llama_index.core.embeddings import MockEmbedding

    import rag.build_index as build_index

    fetched = []
    monkeypatch.setattr(build_index, "get_embed_model", lambda: MockEmbedding(embed_dim=8))
    monkeypatch.setattr(build_index, "RERANK_ENABLED", True)
    monkeypatch.setattr(build_index, "reranker_files", lambda: fetched.append(1) or "/models/r")
    monkeypatch.setattr(sys, "argv", ["build_index", "--rebuild"])
    assert build_index.main() == 0 and fetched == [1]

    def offline():
        raise OSError("403 Forbidden")

    monkeypatch.setattr(build_index, "reranker_files", offline)
    assert build_index.main() == 2
    assert "Could not load the model BAAI/bge-reranker-v2-m3" in capsys.readouterr().err
