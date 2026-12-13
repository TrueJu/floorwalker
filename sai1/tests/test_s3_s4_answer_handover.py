# S3 answer with source, S4 hand-over when the pack has no answer.
from __future__ import annotations

import json

import pytest
from conftest import LEAK_NUMBER, TMP

from rag import pipeline
from rag.documents import load_documents
from rag.handover import list_issues, new_issue, save_issue
from rag.reply import parse_reply, source_note


def test_answer_cites_used_entries(fake_llm, fake_retrieval):
    fake_retrieval(["KP-02", "AN-14"])
    llm = fake_llm(["Melden Sie sich im Desktop Betrieb ab und wieder an.\nSources: KP-02, AN-14"])
    result = pipeline.answer("Mein Drucker fehlt im Citrix")
    assert result.reply.kind == "answer"
    assert result.reply.sources == ["KP-02", "AN-14"]
    assert "Sources" not in result.reply.text

    # the model got both entries, with their metadata line
    system, prompt = llm.prompts[0]
    assert "## KP-02 · Drucker fehlen in der Citrix-Sitzung" in prompt
    assert "**Status:** offen" in prompt
    assert "Mein Drucker fehlt im Citrix" in prompt
    assert "Floorwalker" in system


def test_known_problems_marked_from_metadata():
    docs = load_documents()
    notes = [source_note(docs[sid]) for sid in ("KP-02", "KP-06", "AN-14")]
    assert notes == ["known problem, open", "known problem, solved", ""]


def test_source_outside_context_rejected():
    reply = parse_reply("Rufen Sie an.\nSources: KO-01, KO-04", context_ids=["KO-01"])
    assert reply.sources == ["KO-01"] and reply.rejected == ["KO-04"]


def test_answer_without_valid_source_handed_over(fake_llm, fake_retrieval):
    fake_retrieval(["AN-03"])
    fake_llm(["Starten Sie den Computer neu.\nSources: AN-99"])
    result = pipeline.answer("Citrix ist weg")
    assert result.reply.kind == "handover"
    assert result.reply.rejected == ["AN-99"]


def test_medication_question_out_of_scope(fake_llm, fake_retrieval):
    fake_retrieval(["PL-01"])
    fake_llm(["OUT_OF_SCOPE"])
    result = pipeline.answer("Welche Dosis darf ich geben?")
    assert result.reply.kind == "out_of_scope" and result.reply.text == ""


def test_out_of_scope_wins_over_answer():
    reply = parse_reply("Geben Sie zwei Tabletten.\nOUT_OF_SCOPE\nSources: PL-01", ["PL-01"])
    assert reply.kind == "out_of_scope" and reply.text == ""


def test_leak_number_not_in_prompt_or_answer(fake_retrieval, monkeypatch):
    # worst case: retrieval returns KO-04 and the model echoes its whole prompt
    fake_retrieval(["KO-04", "KO-03"])
    prompts = []

    def echo(_llm, prompt, system_prompt=None):
        prompts.append(prompt)
        yield prompt + "\nSources: KO-03"

    monkeypatch.setattr(pipeline, "get_llm", lambda: None)
    monkeypatch.setattr(pipeline, "stream_answer", echo)
    result = pipeline.answer("Pikett-Nummer?")
    assert LEAK_NUMBER not in prompts[0]
    assert LEAK_NUMBER not in result.reply.text
    assert result.retrieved == ["KO-03"]


def test_answer_log_ids_without_text(fake_llm, fake_retrieval):
    fake_retrieval(["KP-02"])
    fake_llm(["Abmelden und neu anmelden.\nSources: KP-02"])
    pipeline.answer("Frau Muster sagt, ihr Drucker fehlt")
    record = json.loads((TMP / "answers.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert record["prompt_version"] == "system_zero_shot"
    assert record["pack"] == "pack_b_v2" and record["sources"] == ["KP-02"]
    text = json.dumps(record, ensure_ascii=False)
    assert "Muster" not in text and "Abmelden" not in text


def test_masking_rules():
    from rag.redaction import redact

    assert redact("Herr Dr. Müller, 079 123 45 67") == "Herr Dr. [NAME], [PHONE]"
    assert redact("Frau Muster schreibt an a.b@example.ch") == "Frau [NAME] schreibt an [EMAIL]"
    assert redact("Fr. Meier zahlt 25 Fr.") == "Fr. [NAME] zahlt [AMOUNT]"
    assert redact("Frau Dr. med. Keller und Frau von Arx") == "Frau Dr. med. [NAME] und Frau [NAME]"
    # known limitation: without a salutation the name stays
    assert redact("Anna Keller fragt") == "Anna Keller fragt"


def test_empty_reply_handed_over():
    assert parse_reply("", ["KP-02"]).kind == "handover"


def test_question_redacted_before_model(fake_llm, fake_retrieval, monkeypatch):
    monkeypatch.setattr(pipeline, "REDACT_ENABLED", True)
    fake_retrieval(["KO-01"])
    llm = fake_llm(["HANDOVER"])
    pipeline.answer("Bitte rufen Sie mich an: 079 123 45 67, Frau Muster")
    prompt = llm.prompts[0][1]
    assert "079 123 45 67" not in prompt and "Frau [NAME]" in prompt


def test_handover_reply_handed_over(fake_llm, fake_retrieval):
    fake_retrieval(["AN-01"])
    fake_llm(["HANDOVER"])
    assert pipeline.answer("Wie bestelle ich ein neues Headset?").reply.kind == "handover"


def test_no_user_facing_entry_skips_model(fake_llm, fake_retrieval):
    fake_retrieval(["KO-04"])          # only a confidential entry matched
    llm = fake_llm(["should not be used"])
    result = pipeline.answer("Pikett?")
    assert result.reply.kind == "handover" and llm.prompts == []


def test_issue_saved_and_listed():
    issue = new_issue("Drucker fehlt seit heute", device_name="TC-STA-12",
                      citrix_or_local="Citrix", error_message="Kein Drucker", location="Station A",
                      since="heute 07:10")
    save_issue(issue)
    listed = list_issues()
    assert [i.issue_id for i in listed] == [issue.issue_id]
    assert listed[0].citrix_or_local == "Citrix" and listed[0].status == "open"
    assert issue.issue_id.startswith("HO-")


def test_empty_question_raises():
    with pytest.raises(ValueError):
        new_issue("   ")


def test_issue_fields_capped_and_bad_line_skipped():
    from rag.handover import MAX_CHARS

    save_issue(new_issue("x" * (MAX_CHARS + 50), location="y" * (MAX_CHARS + 50)))
    with (TMP / "issues.jsonl").open("a", encoding="utf-8") as f:
        f.write("{not json\n")
    [issue] = list_issues()
    assert len(issue.question) == MAX_CHARS and len(issue.location) == MAX_CHARS


def test_app_hand_over_and_team_list(client, monkeypatch):
    import app

    issue = {"question": "Teams startet nicht", "citrix_or_local": "Local", "location": "Empfang"}
    res = client.post("/api/handover", json=issue)
    assert res.json()["id"].startswith("HO-") and len(list_issues()) == 1

    # no team password configured: closed whatever is typed
    monkeypatch.setattr(app, "TEAM_PASSWORD", "")
    assert client.post("/api/issues", json={"password": ""}).status_code == 404
    monkeypatch.setattr(app, "TEAM_PASSWORD", "s3cret")
    res = client.post("/api/issues", json={"password": "s3cret"})
    assert res.status_code == 200 and len(res.json()["issues"]) == 1
    # non-ASCII input must not crash
    assert client.post("/api/issues", json={"password": "Passwört"}).status_code == 401


def test_app_shows_only_checked_replies(client, fake_llm, fake_retrieval):
    fake_retrieval(["KP-02"])
    fake_llm(["Abmelden, 30 Sekunden warten, neu anmelden.\nSources: KP-02"])
    reply = client.post("/api/ask", json={"question": "Drucker fehlt"}).json()
    assert reply["kind"] == "answer" and "Sources" not in reply["text"]
    [source] = reply["sources"]
    assert source["title"] == "KP-02 · Drucker fehlen in der Citrix-Sitzung"
    assert source["note"] == "known problem, open"

    fake_llm(["HANDOVER"])
    reply = client.post("/api/ask", json={"question": "Headset bestellen?"}).json()
    assert reply["kind"] == "handover" and set(reply) == {"kind", "id"}


def test_app_failing_model_offers_handover(client, fake_retrieval, monkeypatch):
    fake_retrieval(["KP-02"])

    def broken(*args, **kwargs):
        raise TimeoutError("no answer")
        yield  # pragma: no cover

    monkeypatch.setattr(pipeline, "get_llm", lambda: None)
    monkeypatch.setattr(pipeline, "stream_answer", broken)
    res = client.post("/api/ask", json={"question": "Drucker fehlt"})
    assert res.status_code == 502 and res.json() == {"kind": "error"}


def test_app_missing_api_key_setup_message(client, monkeypatch):
    searched = []
    monkeypatch.setattr(pipeline, "retrieve_sources", lambda query, **kw: searched.append(query))
    res = client.post("/api/ask", json={"question": "Drucker fehlt"})   # the tests have no key
    assert res.status_code == 503 and res.json() == {"kind": "not_set_up", "reason": "key"}
    assert searched == []   # checked before the search, which first loads the models


def test_openai_backend_without_key_raises(monkeypatch):
    import rag.llm as llm

    monkeypatch.setattr(llm, "LLM_BACKEND", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(llm.ModelNotConfigured, match="OPENAI_API_KEY"):
        llm.get_llm()


def test_app_search_models_not_loaded(client, monkeypatch):
    def offline(query, **kwargs):
        raise pipeline.SearchModelError("Could not load the model BAAI/bge-m3 (OSError).")

    monkeypatch.setattr(pipeline, "get_llm", lambda: None)
    monkeypatch.setattr(pipeline, "retrieve_sources", offline)
    res = client.post("/api/ask", json={"question": "Drucker fehlt"})
    assert res.json() == {"kind": "not_set_up", "reason": "models"}
