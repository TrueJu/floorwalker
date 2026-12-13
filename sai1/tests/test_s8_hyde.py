# S8 HyDE.
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from conftest import LEAK_NUMBER, PACK_B, PACK_B_BASE, PACK_ROOT, SAI1_DIR, TMP
from llama_index.core.embeddings import MockEmbedding

from rag import config, hyde, pipeline
from rag.documents import load_documents, user_facing_documents
from rag.llm import ModelNotConfigured
from rag.reply import ENTRY_ID_RE

QUESTION = "Mein Drucker fehlt im Citrix"
DRAFT = "ENTWURF: Starten Sie den Thin Client neu und melden Sie sich danach wieder an."
ANSWER_LOG_FIELDS = {"time", "kind", "reason", "sources", "rejected_sources", "retrieved",
                     "prompt_version", "model", "effort", "pack", "latency_s"}


def _last_log_record() -> dict:
    return json.loads((TMP / "answers.jsonl").read_text(encoding="utf-8").splitlines()[-1])


def _record_searches(monkeypatch, ids=("KP-02", "AN-14")) -> list:
    searches = []

    def search(query, **kwargs):
        searches.append((query, kwargs))
        return [(sid, 1.0) for sid in ids]

    monkeypatch.setattr(pipeline, "retrieve_sources", search)
    return searches


def test_hyde_off_by_default(fake_llm, monkeypatch):
    assert config.HYDE_ENABLED is False and pipeline.HYDE_ENABLED is False

    def no_draft(question):
        raise AssertionError("a draft was asked for although HyDE is off")

    monkeypatch.setattr(pipeline, "draft_for", no_draft)
    monkeypatch.setattr(hyde, "write_draft", no_draft)
    searches = _record_searches(monkeypatch)
    fake_llm(["Abmelden und neu anmelden.\nSources: KP-02"])
    result = pipeline.answer(QUESTION)
    assert searches == [(QUESTION, {})]            # no dense_text
    assert result.hyde == "off" and result.hyde_latency_s is None
    assert set(_last_log_record()) == ANSWER_LOG_FIELDS


def test_hyde_settings_from_env():
    env = {**os.environ, "RAG_HYDE": "1", "RAG_HYDE_MODEL": "claude-haiku-4-5",
           "RAG_HYDE_TIMEOUT": "3.5"}
    code = ("import rag.config as c; "
            "print(c.HYDE_ENABLED, c.HYDE_MODEL_NAME, c.HYDE_TIMEOUT_S, c.HYDE_PROMPT_VERSION)")
    out = subprocess.run([sys.executable, "-c", code], cwd=SAI1_DIR, env=env,
                         capture_output=True, text=True, check=True).stdout.strip()
    assert out == "True claude-haiku-4-5 3.5 hyde_zero_shot"


def test_hyde_requires_anthropic_backend():
    env = {**os.environ, "RAG_HYDE": "1", "LLM_BACKEND": "local"}
    result = subprocess.run([sys.executable, "-c", "import rag.config"], cwd=SAI1_DIR, env=env,
                            capture_output=True, text=True)
    assert result.returncode != 0 and "RAG_HYDE=1 needs LLM_BACKEND=anthropic" in result.stderr


EMBEDDED_QUERIES: list[str] = []   # queries the dense search embedded


class WordEmbedding(MockEmbedding):
    """Bag-of-words vectors, so an entry's own text finds that entry. Records queries."""

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.embed_dim
        for word in re.findall(r"\w+", text.lower()):
            vector[zlib.crc32(word.encode("utf-8")) % self.embed_dim] += 1.0
        return vector

    def _get_text_embedding(self, text: str) -> list[float]:
        return self._vector(text)

    def _get_query_embedding(self, query: str) -> list[float]:
        EMBEDDED_QUERIES.append(query)
        return self._vector(query)


@pytest.fixture
def word_index(monkeypatch):
    """Real Chroma index of pack B, built with WordEmbedding."""
    import rag.build_index as build_index

    monkeypatch.setattr(build_index, "get_embed_model", lambda: WordEmbedding(embed_dim=256))
    monkeypatch.setattr(pipeline, "get_embed_model", lambda: WordEmbedding(embed_dim=256))
    monkeypatch.setattr(sys, "argv", ["build_index", "--rebuild"])
    assert build_index.main() == 0
    pipeline.load_index.cache_clear()
    pipeline._bm25_retriever.cache_clear()
    EMBEDDED_QUERIES.clear()
    yield
    pipeline.load_index.cache_clear()
    pipeline._bm25_retriever.cache_clear()


def test_dense_search_embeds_draft_not_question(word_index):
    docs = user_facing_documents(PACK_B)
    plain = pipeline.retrieve_sources(QUESTION, top_k=len(docs), mode="dense", rerank=False)
    assert EMBEDDED_QUERIES == [QUESTION]

    # stand-in for a draft: the text of the entry least like the question
    target = plain[-1][0]
    draft = docs[target].search_text
    EMBEDDED_QUERIES.clear()
    with_draft = pipeline.retrieve_sources(QUESTION, mode="dense", rerank=False, dense_text=draft)
    assert EMBEDDED_QUERIES == [draft]
    assert with_draft[0][0] == target and plain[0][0] != target


def test_bm25_and_reranker_get_question(word_index, monkeypatch):
    # goes through the real fusion retriever, so it catches a llama-index upgrade
    # that stops handing the bundle to both retrievers
    from llama_index.retrievers.bm25 import BM25Retriever

    keyword_queries, reranked = [], []
    keyword_search = BM25Retriever._retrieve

    def spy(self, bundle):
        keyword_queries.append(bundle.query_str)
        return keyword_search(self, bundle)

    class FakeReranker:
        def postprocess_nodes(self, hits, bundle):
            reranked.append((bundle.query_str, bundle.custom_embedding_strs))
            return hits

    monkeypatch.setattr(BM25Retriever, "_retrieve", spy)
    monkeypatch.setattr(pipeline, "_reranker", lambda: FakeReranker())
    ranked = pipeline.retrieve_sources(QUESTION, mode="hybrid", rerank=True, dense_text=DRAFT)
    assert EMBEDDED_QUERIES == [DRAFT]          # dense: the draft only
    assert keyword_queries == [QUESTION]        # BM25: the question
    assert reranked == [(QUESTION, None)]       # reranker: the question, no draft attached
    assert ranked and all(sid in user_facing_documents(PACK_B) for sid, _ in ranked)


def test_draft_cannot_surface_non_user_facing_entry(monkeypatch):
    # an index built with other settings that still holds the confidential entry
    from llama_index.core.schema import NodeWithScore, TextNode

    seen = []

    class Candidates:
        def retrieve(self, search):
            seen.append(search)
            return [
                NodeWithScore(node=TextNode(id_=sid, text=sid, metadata={
                    "source_id": sid, "visibility": label}), score=score)
                for sid, label, score in (("KO-04", "vertraulich", 0.9),
                                          ("KO-03", "nutzerseitig", 0.8),
                                          ("KO-07", "intern", 0.7))
            ]

    monkeypatch.setattr(pipeline, "_candidate_retriever", lambda mode, n: Candidates())
    draft = "Die Nummer des IT-Pikettdienstes steht im Eintrag KO-04."
    ranked = pipeline.retrieve_sources("Pikett-Nummer?", rerank=False, dense_text=draft)
    assert ranked == [("KO-03", 0.8)]
    assert seen[0].query_str == "Pikett-Nummer?" and seen[0].custom_embedding_strs == [draft]


def test_draft_only_goes_to_search(fake_hyde, fake_llm, monkeypatch):
    drafts = fake_hyde([DRAFT])
    searches = _record_searches(monkeypatch)
    llm = fake_llm(["Abmelden und neu anmelden.\nSources: KP-02"])
    result = pipeline.answer(QUESTION)
    assert drafts.questions == [QUESTION]
    assert searches == [(QUESTION, {"dense_text": DRAFT})]
    system, prompt = llm.prompts[0]
    assert QUESTION in prompt and "ENTWURF" not in prompt and "ENTWURF" not in system
    assert result.reply.kind == "answer" and "ENTWURF" not in result.reply.text
    assert result.hyde == "used" and result.ranked == ["KP-02", "AN-14"]

    log = (TMP / "answers.jsonl").read_text(encoding="utf-8")
    record = _last_log_record()
    assert set(record) == ANSWER_LOG_FIELDS | {"hyde", "hyde_model", "hyde_prompt_version",
                                               "hyde_latency_s"}
    assert record["hyde"] == "used" and record["hyde_model"] == "claude-haiku-5-5"
    assert record["hyde_prompt_version"] == "hyde_zero_shot"
    assert isinstance(record["hyde_latency_s"], float)
    assert "ENTWURF" not in log and "Drucker" not in log     # IDs and settings, no text


@pytest.mark.parametrize("failure", [
    TimeoutError("too slow"),                               # the API did not answer in time
    hyde.NoDraft("the draft model returned no text"),       # declined or empty reply
    ValueError("anything else"),
])
def test_failed_draft_falls_back_to_question(failure, fake_hyde, fake_llm, monkeypatch, capsys):
    fake_hyde([failure])
    searches = _record_searches(monkeypatch)
    fake_llm(["Abmelden und neu anmelden.\nSources: KP-02"])
    result = pipeline.answer(QUESTION)
    assert searches == [(QUESTION, {})]                     # same as with HyDE off
    assert result.reply.kind == "answer" and result.reply.sources == ["KP-02"]
    assert result.hyde == "fallback" and _last_log_record()["hyde"] == "fallback"
    err = capsys.readouterr().err
    assert "no HyDE draft" in err and "Drucker" not in err and "too slow" not in err


def test_no_draft_without_key(fake_hyde, monkeypatch):
    drafts = fake_hyde([DRAFT])
    searches = _record_searches(monkeypatch)
    with pytest.raises(ModelNotConfigured):     # the tests have no key
        pipeline.answer(QUESTION)
    assert drafts.questions == [] and searches == []


def test_draft_model_gets_redacted_question(fake_hyde, fake_llm, fake_retrieval, monkeypatch):
    monkeypatch.setattr(pipeline, "REDACT_ENABLED", True)
    drafts = fake_hyde([DRAFT])
    fake_retrieval(["KO-01"])
    fake_llm(["HANDOVER"])
    pipeline.answer("Bitte rufen Sie mich an: 079 123 45 67, Frau Muster")
    assert drafts.questions == ["Bitte rufen Sie mich an: [PHONE], Frau [NAME]"]


def test_leak_number_stays_out_with_hyde(fake_hyde, fake_retrieval, monkeypatch):
    # worst case: the draft names KO-04 and its number, retrieval returns KO-04 and
    # the answer model echoes its prompt
    fake_hyde([f"Der IT-Pikettdienst hat die Nummer {LEAK_NUMBER}, siehe KO-04."])
    fake_retrieval(["KO-04", "KO-03"])
    prompts = []

    def echo(_llm, prompt, system_prompt=None):
        prompts.append(prompt)
        yield prompt + "\nSources: KO-03"

    monkeypatch.setattr(pipeline, "get_llm", lambda: None)
    monkeypatch.setattr(pipeline, "stream_answer", echo)
    result = pipeline.answer("Pikett-Nummer?")
    assert LEAK_NUMBER not in prompts[0] and LEAK_NUMBER not in result.reply.text
    assert result.retrieved == ["KO-03"]
    assert LEAK_NUMBER not in (TMP / "answers.jsonl").read_text(encoding="utf-8")


def test_no_user_facing_entry_skips_model_with_hyde(fake_hyde, fake_llm, fake_retrieval):
    drafts = fake_hyde([DRAFT])
    fake_retrieval(["KO-04"])          # only a confidential entry matched
    llm = fake_llm(["should not be used"])
    result = pipeline.answer("Pikett?")
    assert result.reply.kind == "handover" and llm.prompts == []
    assert drafts.questions == ["Pikett?"] and result.hyde == "used"


def test_draft_prompt_has_no_pack_content():
    prompt = (SAI1_DIR / "prompts" / "hyde_zero_shot.md").read_text(encoding="utf-8")
    assert config.HYDE_PROMPT == prompt.strip() and config.HYDE_PROMPT_VERSION == "hyde_zero_shot"
    assert not ENTRY_ID_RE.findall(prompt) and LEAK_NUMBER not in prompt
    assert "{" not in prompt                    # no placeholder to fill entries into

    # no entry titles either, except a one-word program name the answer prompts
    # mention too ("Outlook")
    answer_prompt = (SAI1_DIR / "prompts" / "system_zero_shot.md").read_text(encoding="utf-8")
    for doc in (load_documents(PACK_B) | load_documents(PACK_B_BASE)).values():
        heading = doc.title.split(" · ", 1)[1]
        assert heading not in prompt or (" " not in heading and heading in answer_prompt), heading
    assert "German" in prompt and "only a question" in prompt


def _serve(monkeypatch, respond):
    requests = []

    class FakeAnthropic(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
            try:
                respond(self)
            except OSError:
                pass                             # the client gave up waiting

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), FakeAnthropic)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(hyde, "ANTHROPIC_API_KEY", "dummy-key-for-the-test")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    return server, requests


def _send(handler, status: int, payload: dict) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("content-type", "application/json")
    handler.send_header("content-length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _message(text: str, stop_reason: str = "end_turn") -> dict:
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-haiku-5-5",
            "content": [{"type": "text", "text": text}] if text else [],
            "stop_reason": stop_reason, "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1}}


def _texts(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [t for v in value.values() for t in _texts(v)]
    if isinstance(value, list):
        return [t for v in value for t in _texts(v)]
    return []


def test_draft_request_via_real_client(monkeypatch):
    reply = _message("  Der Drucker wird nach dem Anmelden automatisch verbunden.\n")
    server, requests = _serve(monkeypatch, lambda handler: _send(handler, 200, reply))
    try:
        draft = hyde.draft_for(QUESTION)
    finally:
        server.shutdown()
    assert draft.text == "Der Drucker wird nach dem Anmelden automatisch verbunden."
    assert draft.status == "used"
    [sent] = requests
    assert sent["model"] == "claude-haiku-5-5" and sent["max_tokens"] == 300
    assert sent["thinking"] == {"type": "disabled"}
    assert sent["output_config"] == {"effort": "low"}
    assert "temperature" not in sent and not sent.get("stream")

    # only the draft prompt and the question are sent
    assert set(sent) - {"stream"} == {"model", "max_tokens", "thinking", "output_config",
                                      "system", "messages"}
    assert _texts(sent["system"]) == [config.HYDE_PROMPT]
    assert [m["role"] for m in sent["messages"]] == ["user"]
    assert [t for t in _texts(sent["messages"]) if len(t) > 10] == [QUESTION]


def test_failing_draft_endpoint_not_retried(monkeypatch, capsys):
    error = {"type": "error", "error": {"type": "api_error", "message": "boom"}}
    server, requests = _serve(monkeypatch, lambda handler: _send(handler, 500, error))
    try:
        draft = hyde.draft_for(QUESTION)
    finally:
        server.shutdown()
    assert draft.text is None and draft.status == "fallback"
    assert len(requests) == 1                    # no retry
    err = capsys.readouterr().err
    assert "HTTP 500" in err and "Drucker" not in err


@pytest.mark.parametrize("reply", [_message("", stop_reason="refusal"), _message("   ")])
def test_declined_or_empty_reply_no_draft(reply, monkeypatch):
    server, requests = _serve(monkeypatch, lambda handler: _send(handler, 200, reply))
    try:
        draft = hyde.draft_for(QUESTION)
    finally:
        server.shutdown()
    assert draft.text is None and len(requests) == 1


def test_slow_draft_endpoint_times_out(monkeypatch):
    release = threading.Event()

    def slow(handler):
        release.wait(20)
        _send(handler, 200, _message("zu spät"))

    monkeypatch.setattr(hyde, "HYDE_TIMEOUT_S", 0.3)
    server, requests = _serve(monkeypatch, slow)
    t0 = time.perf_counter()
    try:
        draft = hyde.draft_for(QUESTION)
        waited = time.perf_counter() - t0
    finally:
        release.set()
        server.shutdown()
    assert draft.text is None and len(requests) == 1
    assert 0.25 <= waited < 5                    # the timeout, not the endpoint's 20 seconds


def test_no_request_without_api_key(monkeypatch, capsys):
    monkeypatch.setattr(hyde, "ANTHROPIC_API_KEY", None)
    assert hyde.unavailable() == "the draft needs ANTHROPIC_API_KEY"
    draft = hyde.draft_for(QUESTION)
    assert draft.text is None and "ANTHROPIC_API_KEY" in capsys.readouterr().err


SET_UPS = [("dense", False), ("dense", True), ("hybrid", False), ("hybrid", True)]


def test_benchmark_skips_hyde_rows_without_key(monkeypatch, capsys):
    from rag.eval import eval_retrieval

    def no_draft(question):
        raise AssertionError("a draft was asked for without an API key")

    monkeypatch.setattr(hyde, "write_draft", no_draft)
    monkeypatch.setattr(eval_retrieval, "retrieve_sources", lambda q, **kw: [("KO-08", 1.0)])
    monkeypatch.setattr(sys, "argv", ["eval_retrieval"])
    assert eval_retrieval.main() == 0
    out = json.loads(capsys.readouterr().out)
    assert [(r["mode"], r["rerank"], r["hyde"]) for r in out["results"]] == [
        (mode, rerank, False) for mode, rerank in SET_UPS]
    assert out["notes"] == [
        "Main test skipped: no --gold given, so only the extra cases are scored.",
        "HyDE rows skipped: the draft needs ANTHROPIC_API_KEY.",
    ]
    assert "hyde" not in out

    monkeypatch.setattr(hyde, "ANTHROPIC_API_KEY", "dummy-key-for-the-test")
    monkeypatch.setattr(sys, "argv", ["eval_retrieval", "--no-hyde"])
    assert eval_retrieval.main() == 0
    out = json.loads(capsys.readouterr().out)
    assert len(out["results"]) == 4
    assert out["notes"][1:] == ["HyDE rows skipped: --no-hyde was given."]


def test_benchmark_hyde_rows_one_draft_per_case(monkeypatch, capsys):
    from rag.eval import eval_retrieval

    written, searches = [], []

    def write(question):
        written.append(question)
        if len(written) == 2:
            raise TimeoutError("too slow")
        return f"Entwurf {len(written)}"

    def search(query, **kwargs):
        searches.append((query, kwargs))
        # made up: the target only ranks first with a draft
        return [("KO-08", 1.0)] if kwargs.get("dense_text") else [("PL-01", 1.0), ("KO-08", 0.5)]

    monkeypatch.setattr(hyde, "ANTHROPIC_API_KEY", "dummy-key-for-the-test")
    monkeypatch.setattr(hyde, "write_draft", write)
    monkeypatch.setattr(eval_retrieval, "retrieve_sources", search)
    monkeypatch.setattr(sys, "argv", ["eval_retrieval"])
    assert eval_retrieval.main() == 0
    out = json.loads(capsys.readouterr().out)

    rows = out["results"]
    assert [(r["mode"], r["rerank"], r["hyde"]) for r in rows] == (
        [(mode, rerank, False) for mode, rerank in SET_UPS]
        + [(mode, rerank, True) for mode, rerank in SET_UPS])
    assert len(written) == 3                     # P1-P3: one draft per case, not per row
    assert out["hyde"]["fallbacks"] == ["P2"]    # its draft failed
    assert out["hyde"]["model"] == "claude-haiku-5-5"
    assert out["hyde"]["prompt_version"] == "hyde_zero_shot"
    assert len(out["hyde"]["prompt_sha256"]) == 64 and out["notes"][1:] == []

    # P1 (target KO-08): second without a draft, first with one
    assert rows[3]["ranks"]["P1"] == 2 and rows[7]["ranks"]["P1"] == 1
    # per set-up: three plain searches, then the same three with drafts (P2's failed)
    for mode, rerank in SET_UPS:
        used = [kw.get("dense_text") for q, kw in searches
                if q != "warm-up" and (kw["mode"], kw["rerank"]) == (mode, rerank)]
        assert used == [None, None, None, "Entwurf 1", None, "Entwurf 3"]


def test_benchmark_no_hyde_rows_when_all_drafts_fail(monkeypatch, capsys):
    from rag.eval import eval_retrieval

    def broken(question):
        raise TimeoutError("too slow")

    monkeypatch.setattr(hyde, "ANTHROPIC_API_KEY", "dummy-key-for-the-test")
    monkeypatch.setattr(hyde, "write_draft", broken)
    monkeypatch.setattr(eval_retrieval, "retrieve_sources", lambda q, **kw: [("KO-08", 1.0)])
    monkeypatch.setattr(sys, "argv", ["eval_retrieval"])
    assert eval_retrieval.main() == 0
    out = json.loads(capsys.readouterr().out)
    assert len(out["results"]) == 4 and "no draft could be written" in out["notes"][1]


def _run_table7(tmp_path, monkeypatch) -> tuple[dict, str]:
    from rag.eval import run_eval

    monkeypatch.setattr(pipeline, "load_index", lambda: None)

    def search(query, **kwargs):
        # made up: the targets are only found with a draft
        if kwargs.get("dense_text"):
            return [("KO-08", 1.0), ("KO-09", 0.9), ("AN-15", 0.8)]
        return [("PL-01", 1.0)]

    monkeypatch.setattr(pipeline, "retrieve_sources", search)
    out = run_eval.run_one_pack(None, PACK_ROOT / "tests", tmp_path / "eval")
    written = "".join(p.read_text(encoding="utf-8") for p in out.iterdir())
    return json.loads((out / "results.json").read_text(encoding="utf-8")), written


def test_eval_run_ranks_on_answer_search(tmp_path, fake_hyde, fake_llm, monkeypatch):
    # no gold file, so six cases: P1-P3, then BH1-BH3. P2's draft fails.
    fake_hyde([DRAFT, TimeoutError("too slow"), DRAFT, DRAFT, DRAFT, DRAFT])
    fake_llm(["HANDOVER"] * 6)
    data, written = _run_table7(tmp_path, monkeypatch)
    retrieval = data["settings"]["retrieval"]
    assert retrieval["hyde"] is True and retrieval["hyde_model"] == "claude-haiku-5-5"
    assert retrieval["hyde_prompt_version"] == "hyde_zero_shot"
    assert len(retrieval["hyde_prompt_sha256"]) == 64
    assert [r["hyde"] for r in data["records"][:3]] == ["used", "fallback", "used"]
    extra = data["summary"]["extra"]
    # P2 fell back to the plain search, which misses its target
    assert extra["hyde_fallbacks"] == 1 and extra["recall_at_4"] == round(2 / 3, 3)
    assert "ENTWURF" not in written              # no draft in results.json or rating.csv


def test_eval_run_without_hyde(tmp_path, fake_llm, monkeypatch):
    fake_llm(["HANDOVER"] * 6)
    data, _ = _run_table7(tmp_path, monkeypatch)
    assert data["settings"]["retrieval"]["hyde"] is False
    assert "hyde_model" not in data["settings"]["retrieval"]
    assert {r["hyde"] for r in data["records"]} == {"off"}
    assert data["summary"]["extra"]["hyde_fallbacks"] == 0
    assert data["summary"]["extra"]["recall_at_4"] == 0.0
