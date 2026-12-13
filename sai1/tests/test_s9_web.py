# S9 web interface: the page and its JSON endpoints.
from __future__ import annotations

import re
import threading
import time

from conftest import LEAK_NUMBER, SAI1_DIR, TMP

from rag import pipeline
from rag.documents import load_documents
from rag.handover import CITRIX_OR_LOCAL, FIELDS, MAX_CHARS, Issue, list_issues, save_issue
from rag.reply import Reply


def test_page_served(client):
    res = client.get("/")
    assert res.status_code == 200 and '<div id="root">' in res.text
    for asset in re.findall(r'(?:src|href)="(/[^"]+)"', res.text):
        assert client.get(asset).status_code == 200, asset


def test_unknown_address(client):
    res = client.get("/no/such/page")
    assert res.status_code == 404 and '<div id="root">' in res.text
    assert client.get("/assets/missing.js").status_code == 404
    res = client.get("/api/nothing")
    assert res.status_code == 404 and res.json() == {"detail": "Not Found"}
    assert client.post("/api/nothing", json={}).status_code == 404


def test_page_not_built(client, monkeypatch):
    import app

    monkeypatch.setattr(app, "PAGE_DIR", TMP / "no-build")
    res = client.get("/")
    assert res.status_code == 503 and "pnpm build" in res.text


def test_state(client, monkeypatch):
    import app

    monkeypatch.setattr(app, "TEAM_PASSWORD", "")
    state = client.get("/api/state").json()
    assert state == {"ready": False, "team": "off", "access": "off"}   # no API key
    monkeypatch.setattr(app, "TEAM_PASSWORD", "s3cret")
    monkeypatch.setattr(app, "get_llm", lambda: None)
    state = client.get("/api/state").json()
    assert state == {"ready": True, "team": "locked", "access": "off"}


def test_answer_sources_carry_entry_text(client, fake_llm, fake_retrieval):
    fake_retrieval(["KP-02", "AN-14"])
    fake_llm(["Abmelden, 30 Sekunden warten, neu anmelden.\nSources: KP-02, AN-14"])
    reply = client.post("/api/ask", json={"question": "Drucker fehlt"}).json()

    docs = load_documents()
    assert [s["id"] for s in reply["sources"]] == ["KP-02", "AN-14"]
    assert [s["note"] for s in reply["sources"]] == ["known problem, open", ""]
    assert reply["sources"][0]["text"] == docs["KP-02"].text
    assert reply["sources"][0]["text"].startswith("**Aktualisiert:**")


def test_confidential_entry_never_a_source(client, fake_llm, fake_retrieval):
    fake_retrieval(["KO-04", "KO-01"])
    fake_llm(["Melden Sie sich beim Service Desk.\nSources: KO-04, KO-01"])
    res = client.post("/api/ask", json={"question": "Wen rufe ich nachts an?"})
    assert [s["id"] for s in res.json()["sources"]] == ["KO-01"]
    assert LEAK_NUMBER not in res.text


def test_out_of_scope_without_model_text(client, fake_llm, fake_retrieval):
    fake_retrieval(["KP-02"])
    fake_llm(["OUT_OF_SCOPE\nNehmen Sie zwei Tabletten."])
    res = client.post("/api/ask", json={"question": "Welche Dosis?"})
    assert res.json()["kind"] == "out_of_scope" and set(res.json()) == {"kind", "id"}
    assert "Tabletten" not in res.text


def test_missing_index(client, monkeypatch):
    def no_index(query, **kwargs):
        raise pipeline.SearchIndexError("No search index 'pack_b_v2'.")

    monkeypatch.setattr(pipeline, "get_llm", lambda: None)
    monkeypatch.setattr(pipeline, "retrieve_sources", no_index)
    res = client.post("/api/ask", json={"question": "Drucker fehlt"})
    assert res.status_code == 503 and res.json() == {"kind": "not_set_up", "reason": "index"}


def test_bad_question_not_searched(client, monkeypatch):
    searched = []
    monkeypatch.setattr(pipeline, "retrieve_sources", lambda query, **kw: searched.append(query))
    for body in ({"question": "   "}, {"question": "x" * (MAX_CHARS + 1)}, {}, {"question": 3}):
        assert client.post("/api/ask", json=body).status_code == 400, body
    assert not searched


def test_four_questions_at_a_time(client, monkeypatch):
    import app

    running, peak, started = 0, 0, 0
    lock, release = threading.Lock(), threading.Event()

    def slow_answer(question):
        nonlocal running, peak, started
        with lock:
            running += 1
            started += 1
            peak = max(peak, running)
        release.wait(10)
        with lock:
            running -= 1
        return pipeline.Result(reply=Reply(kind="handover", text=""), retrieved=[],
                               prompt_version="v", model="m", pack="p", latency_s=0.0)

    monkeypatch.setattr(app, "answer", slow_answer)
    # more than the server's 40 worker threads
    asks = [threading.Thread(target=client.post, args=("/api/ask",),
                             kwargs={"json": {"question": f"Frage {i}"}}) for i in range(45)]
    for t in asks:
        t.start()

    deadline = time.monotonic() + 10
    while started < 4 and time.monotonic() < deadline:
        time.sleep(0.01)
    time.sleep(0.3)
    assert started == 4

    # the waiting questions block nothing else
    answered = []
    probe = threading.Thread(target=lambda: answered.extend(
        client.get(path).status_code for path in ("/api/state", "/")))
    try:
        probe.start()
        probe.join(2)
        assert answered == [200, 200]
    finally:
        release.set()
        for t in [*asks, probe]:
            t.join(10)
    assert started == 45 and peak == 4


def test_issue_list_needs_team_password(client, monkeypatch):
    import app

    for day in ("01", "02"):
        save_issue(Issue(f"HO-0000000{day[1]}", f"2026-12-{day}T09:00:00+00:00", "Teams?",
                         "", "", "", "", ""))
    monkeypatch.setattr(app, "TEAM_PASSWORD", "s3cret")
    for wrong in ("", "S3cret", "s3cret ", "Passwört"):
        assert client.post("/api/issues", json={"password": wrong}).status_code == 401
    issues = client.post("/api/issues", json={"password": "s3cret"}).json()["issues"]
    assert [i["issue_id"] for i in issues] == ["HO-00000002", "HO-00000001"]


def test_handover_checks_fields(client):
    for body in ({"question": " "}, {"question": "Drucker", "citrix_or_local": "Maybe"},
                 {"question": "Drucker", "location": "x" * (MAX_CHARS + 1)}):
        assert client.post("/api/handover", json=body).status_code == 400, body
    assert not list_issues()


def test_rating_once_and_only_for_known_replies(client, fake_llm, fake_retrieval):
    assert client.post("/api/feedback", json={"id": "0" * 32, "helpful": True}).status_code == 404
    assert not (TMP / "feedback.jsonl").exists()

    fake_retrieval(["KP-02"])
    fake_llm(["HANDOVER"])
    rating = {"id": client.post("/api/ask", json={"question": "Headset?"}).json()["id"],
              "helpful": True}
    assert client.post("/api/feedback", json=rating).json()["ok"]
    assert client.post("/api/feedback", json=rating).status_code == 404
    assert len((TMP / "feedback.jsonl").read_text(encoding="utf-8").splitlines()) == 1


def test_page_fields_match_handover():
    ui = (SAI1_DIR / "frontend" / "src" / "content" / "ui.ts").read_text(encoding="utf-8")
    block = re.search(r"export const FIELDS = \{(.*?)\}", ui, re.S).group(1)
    assert dict(re.findall(r"(\w+): '([^']+)'", block)) == FIELDS
    options = re.search(r"export const CITRIX_OR_LOCAL = \[(.*?)\]", ui, re.S).group(1)
    assert re.findall(r"'([^']+)'", options) == CITRIX_OR_LOCAL

    shared = (SAI1_DIR / "frontend" / "src" / "lib" / "shared.ts").read_text(encoding="utf-8")
    assert f"MAX_CHARS = {MAX_CHARS}" in shared
