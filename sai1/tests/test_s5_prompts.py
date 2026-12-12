# S5 prompt versions.
from __future__ import annotations

import os
import subprocess
import sys

import pytest
from conftest import PACK_B, PACK_B_BASE, SAI1_DIR

from rag.documents import load_documents
from rag.llm import strip_think
from rag.reply import ENTRY_ID_RE

PROMPTS = SAI1_DIR / "prompts"
VERSIONS = ["system_zero_shot", "system_rodes", "system_few_shot", "system_cot"]


@pytest.mark.parametrize("version", VERSIONS)
def test_prompt_states_use_case_rules(version):
    text = (PROMPTS / f"{version}.md").read_text(encoding="utf-8")
    for rule in ("Floorwalker", "Hypercare Pack", "known problem", "medication advice",
                 "Aktualisiert", "Veraltet", "in German if the question is in German",
                 "any other language, or its language is unclear, answer in English"):
        assert rule in text, f"{version} lacks: {rule}"


def test_user_prompt_has_reply_format():
    user = (PROMPTS / "user.md").read_text(encoding="utf-8")
    for part in ("{context}", "{query}", "Sources: ", "HANDOVER", "OUT_OF_SCOPE"):
        assert part in user


@pytest.mark.parametrize("version", VERSIONS)
def test_prompt_version_from_env(version):
    env = {**os.environ, "RAG_SYSTEM_PROMPT": f"prompts/{version}.md"}
    out = subprocess.run(
        [sys.executable, "-c", "import rag.config as c; print(c.PROMPT_VERSION)"],
        cwd=SAI1_DIR, env=env, capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert out == version


def test_prompt_examples_fictional():
    # example IDs and topics must not occur in the pack
    pack_ids = set(load_documents(PACK_B)) | set(load_documents(PACK_B_BASE))
    pack_text = " ".join(d.text.lower() for d in load_documents(PACK_B).values())
    for version in ("system_rodes", "system_few_shot"):
        text = (PROMPTS / f"{version}.md").read_text(encoding="utf-8")
        assert not set(ENTRY_ID_RE.findall(text)) & pack_ids
        assert "fictional" in text
    for topic in ("headset", "barcode", "time recording", "badge"):
        assert topic not in pack_text


def test_think_block_stripped():
    streamed = ["<think>1. Es geht um den Drucker", " ... 4. KP-02 passt.</think>\n",
                "Abmelden und neu anmelden.\nSources: KP-02"]
    assert "".join(strip_think(streamed)) == "Abmelden und neu anmelden.\nSources: KP-02"


def test_prompt_version_logged(fake_llm, fake_retrieval, monkeypatch):
    import json

    from conftest import TMP

    from rag import pipeline

    monkeypatch.setattr(pipeline, "PROMPT_VERSION", "system_rodes")
    fake_retrieval(["KP-02"])
    fake_llm(["Abmelden.\nSources: KP-02"])
    pipeline.answer("Drucker fehlt")
    record = json.loads((TMP / "answers.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert record["prompt_version"] == "system_rodes"


def test_effort_sent_and_logged(fake_llm, fake_retrieval, monkeypatch):
    import json

    from conftest import TMP

    import rag.llm as llm
    from rag import pipeline

    monkeypatch.setattr(llm, "ANTHROPIC_API_KEY", "dummy-key-for-the-test")
    request = llm.get_llm()._get_all_kwargs()          # what messages.create would get
    assert request["output_config"] == {"effort": "medium"}
    assert "temperature" not in request

    fake_retrieval(["KP-02"])
    fake_llm(["Abmelden.\nSources: KP-02"])
    pipeline.answer("Drucker fehlt")
    record = json.loads((TMP / "answers.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert record["effort"] == "medium"


def test_unknown_effort_rejected():
    env = {**os.environ, "LLM_EFFORT": "maximal"}
    result = subprocess.run([sys.executable, "-c", "import rag.config"], cwd=SAI1_DIR, env=env,
                            capture_output=True, text=True)
    assert result.returncode != 0 and "LLM_EFFORT" in result.stderr


def _claude_events(text, stop_reason):
    events = [
        ("message_start", {"type": "message_start", "message": {
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": [], "stop_reason": None, "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1}}}),
    ]
    if text:
        events += [
            ("content_block_start", {"type": "content_block_start", "index": 0,
                                     "content_block": {"type": "text", "text": ""}}),
            ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {
                "type": "text_delta", "text": text}}),
            ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ]
    return events + [
        ("message_delta", {"type": "message_delta", "usage": {"output_tokens": 5},
                           "delta": {"stop_reason": stop_reason, "stop_sequence": None}}),
        ("message_stop", {"type": "message_stop"}),
    ]


def _ask_fake_claude(monkeypatch, events, requests):
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import rag.llm as llm

    class FakeAnthropic(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.end_headers()
            for name, data in events:
                self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), FakeAnthropic)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        monkeypatch.setattr(llm, "ANTHROPIC_API_KEY", "dummy-key-for-the-test")
        monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
        return "".join(llm.stream_answer(llm.get_llm(), "Drucker fehlt", "Floorwalker rules"))
    finally:
        server.shutdown()


def test_claude_request_via_real_client(monkeypatch):
    # real SDK and llama-index against a local fake endpoint, to catch incompatible
    # library versions (anthropic 2.x broke the integration this way)
    requests = []
    events = _claude_events("Abmelden.\nSources: KP-02", "end_turn")
    text = _ask_fake_claude(monkeypatch, events, requests)
    assert text == "Abmelden.\nSources: KP-02"
    sent = requests[0]
    assert sent["model"] == "claude-opus-5-5" and sent["stream"] is True
    assert sent["output_config"] == {"effort": "medium"} and "temperature" not in sent
    assert sent["max_tokens"] == 16000


def test_claude_refusal_is_an_error(monkeypatch):
    import rag.llm as llm

    with pytest.raises(llm.ModelRefused):
        _ask_fake_claude(monkeypatch, _claude_events("", "refusal"), [])


def test_high_effort_max_tokens():
    code = "import rag.config as c; print(c.LLM_MAX_TOKENS)"
    for effort, expected in (("medium", "16000"), ("xhigh", "64000"), ("max", "64000")):
        env = {**os.environ, "LLM_EFFORT": effort}
        out = subprocess.run([sys.executable, "-c", code], cwd=SAI1_DIR, env=env,
                             capture_output=True, text=True, check=True).stdout.strip()
        assert out == expected, effort
