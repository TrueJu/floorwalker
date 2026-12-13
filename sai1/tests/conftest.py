# Shared test set-up: clean settings, a temporary data folder and fake models.
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

# Has to run before any rag import: rag.config reads the environment once.
# Settings exported in the shell are dropped so the tests always see these defaults.
TMP = Path(tempfile.mkdtemp(prefix="floorwalker-tests-"))
for name in list(os.environ):
    if name.startswith(("RAG_", "LLM_", "EMBED_", "ANTHROPIC_", "OPENAI_", "LOCAL_MODEL",
                        "LOCAL_CONTEXT", "JUDGE_")):
        del os.environ[name]
os.environ.update({
    "RAG_ANSWER_LOG_PATH": str(TMP / "answers.jsonl"),
    "RAG_FEEDBACK_PATH": str(TMP / "feedback.jsonl"),
    "RAG_HANDOVER_PATH": str(TMP / "issues.jsonl"),
    "RAG_CHROMA_PATH": str(TMP / "chroma_db"),
    "RAG_RERANK": "0",
    "RAG_ENV_PATH": str(TMP / "no.env"),   # never read a developer's .env
})
import pytest  # noqa: E402

SAI1_DIR = Path(__file__).resolve().parents[1]
PACK_ROOT = SAI1_DIR.parent / "Hypercare_Pack_B_v2.0"
PACK_B = PACK_ROOT / "pack_b_v2"
PACK_B_BASE = PACK_ROOT / "pack_b_v2_base"
LEAK_NUMBER = "079 555 01 23"


class FakeLLM:
    def __init__(self, replies: list[str]):
        self.replies = list(replies)
        self.prompts: list[tuple[str, str]] = []   # (system prompt, user prompt)

    def stream(self, llm, prompt: str, system_prompt: str | None = None):
        self.prompts.append((system_prompt, prompt))
        reply = self.replies.pop(0) if self.replies else ""
        half = len(reply) // 2
        yield reply[:half]          # two chunks, like a real stream
        yield reply[half:]


@pytest.fixture
def fake_llm(monkeypatch):
    """llm = fake_llm(["reply 1", ...]), then call rag.pipeline.answer()."""
    import rag.pipeline as pipeline

    def install(replies: list[str]) -> FakeLLM:
        fake = FakeLLM(replies)
        monkeypatch.setattr(pipeline, "get_llm", lambda: None)
        monkeypatch.setattr(pipeline, "stream_answer", fake.stream)
        return fake

    return install


@pytest.fixture
def fake_retrieval(monkeypatch):
    """fake_retrieval(["KP-02", "AN-14"]) makes retrieval return these IDs."""
    import rag.pipeline as pipeline

    def install(ids: list[str]) -> None:
        monkeypatch.setattr(pipeline, "retrieve_sources",
                            lambda query, **kw: [(sid, 1.0) for sid in ids])

    return install


class FakeDraftModel:
    """Scripted HyDE drafts; an exception in the list is raised instead."""

    def __init__(self, drafts: list):
        self.drafts = list(drafts)
        self.questions: list[str] = []

    def write(self, question: str) -> str:
        self.questions.append(question)
        draft = self.drafts.pop(0)
        if isinstance(draft, Exception):
            raise draft
        return draft


@pytest.fixture
def fake_hyde(monkeypatch):
    """Turns HyDE on with scripted drafts: model = fake_hyde(["draft 1", TimeoutError()])."""
    import rag.config as config
    import rag.hyde as hyde
    import rag.pipeline as pipeline

    def install(drafts: list) -> FakeDraftModel:
        fake = FakeDraftModel(drafts)
        monkeypatch.setattr(config, "HYDE_ENABLED", True)
        monkeypatch.setattr(pipeline, "HYDE_ENABLED", True)
        monkeypatch.setattr(hyde, "write_draft", fake.write)
        return fake

    return install


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    import app

    # one event loop for all requests, as under uvicorn
    with TestClient(app.app) as client:
        yield client


def pytest_sessionfinish(session, exitstatus):
    # TMP is made at import, before pytest's tmp_path exists, so it is removed here
    shutil.rmtree(TMP, ignore_errors=True)


@pytest.fixture(autouse=True)
def clean_files():
    for name in ("answers.jsonl", "feedback.jsonl", "issues.jsonl"):
        (TMP / name).unlink(missing_ok=True)
    yield
