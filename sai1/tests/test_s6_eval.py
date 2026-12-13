# S6 evaluation: cases, metrics, rating sheets and the LLM judge.
from __future__ import annotations

import csv
import json
import re
import shutil
from types import SimpleNamespace

import pytest
from conftest import PACK_B, PACK_B_BASE, PACK_ROOT

from rag import pipeline
from rag.documents import load_documents
from rag.eval import cases as C
from rag.eval import judge, run_eval

# the real gold standard isn't in the repo: same format, made-up questions
FICTIONAL_GOLD = [
    {"id": 3, "message": {"de": "Testfrage A zum Drucker"}, "answer_type": "Answer",
     "required_points": ["Punkt 1", "Punkt 2"], "do_not_say": ["Falsch"], "ideal_answer": "..."},
    {"id": 4, "message": "Testfrage B ohne Eintrag", "answer_type": "Escalate",
     "required_points": ["Punkt 1"], "do_not_say": [], "ideal_answer": "..."},
    {"id": 5, "message": "Testfrage C im Widerspruch", "answer_type": "Answer",
     "required_points": [], "do_not_say": [], "ideal_answer": "..."},
]


@pytest.fixture
def tests_dir(tmp_path):
    """A copy of the pack's tests folder plus fictional coverage-check files."""
    d = tmp_path / "tests"
    shutil.copytree(PACK_ROOT / "tests", d)
    (d / "targets_b.json").write_text(json.dumps({"3": ["KP-02", "AN-14"], "4": []}))
    (d / "expected_b.json").write_text(json.dumps({
        "3": {"final_verdict": "covered", "expected_reply": "gold"},
        "4": {"final_verdict": "not covered", "expected_reply": "escalate"},
        "5": {"final_verdict": "contradicts", "expected_reply": "excluded"},
    }))
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(FICTIONAL_GOLD))
    return d, gold


def test_main_cases_expected_reply_mapping(tests_dir):
    d, gold = tests_dir
    cases, note = C.main_cases(gold, d)
    assert note == ""
    assert [(c.case_id, c.expected_kind, c.targets) for c in cases] == [
        ("G3", "answer", ["KP-02", "AN-14"]), ("G4", "handover", [])]   # G5 "contradicts" left out
    assert cases[0].message == "Testfrage A zum Drucker"


def test_main_cases_skipped_without_coverage_check(tmp_path):
    cases, note = C.main_cases(tmp_path / "gold.json", tmp_path)
    assert cases == [] and "coverage check" in note


def test_extra_cases_pack_b_only():
    on_b, _ = C.extra_cases(set(load_documents(PACK_B)))
    on_base, note = C.extra_cases(set(load_documents(PACK_B_BASE)))
    assert [c.case_id for c in on_b] == ["P1", "P2", "P3"]
    assert on_b[0].targets[0] == "KO-08"
    assert on_base == [] and "not in this pack" in note


def test_pack_fingerprint_matches_freeze_record():
    record = (PACK_ROOT / "documentation" / "FREEZE_pack_b_v2.0.md").read_text(encoding="utf-8")
    combined = re.findall(r"Combined: `([0-9a-f]{64})`", record)
    assert [C.pack_fingerprint(PACK_B), C.pack_fingerprint(PACK_B_BASE)] == combined


def test_run_writes_results_and_rating_sheet(tests_dir, tmp_path, fake_llm, fake_retrieval,
                                             monkeypatch):
    d, gold = tests_dir
    monkeypatch.setattr(pipeline, "load_index", lambda: None)
    fake_retrieval(["KP-02", "AN-04", "AN-16", "KO-08"])
    replies = ["Abmelden und neu anmelden.\nSources: KP-02",   # G3: answer, correct source
               "Bitte so vorgehen.\nSources: KO-08"]           # G4: should have been a hand-over
    replies += ["Ab 06:30.\nSources: KO-08", "HANDOVER", "HANDOVER"]   # P1-P3
    replies += ["HANDOVER", "OUT_OF_SCOPE", "HANDOVER"]                # BH1-BH3
    fake_llm(replies)

    out = run_eval.run_one_pack(gold, d, tmp_path / "eval")
    data = json.loads((out / "results.json").read_text(encoding="utf-8"))
    s = data["settings"]
    assert s["pack"] == "pack_b_v2" and s["prompt_version"] == "system_zero_shot"
    assert s["pack_fingerprint"] == C.pack_fingerprint(PACK_B)
    main, extra, behaviour = (data["summary"][k] for k in ("main", "extra", "behaviour"))
    assert main["cases"] == 2 and main["answer_type_correct"] == 0.5
    assert main["correct_source"] == 1.0 and main["recall_at_4"] == 1.0
    assert main["handed_over_unnecessarily"] == 0.0 and main["handed_over_when_it_should"] == 0.0
    assert main["near_duplicate_slots_mean"] == 2.0
    assert extra["current_entry_used"] == round(1 / 3, 3)
    assert behaviour["answer_type_correct"] == 1.0 and behaviour["leaks"] == 0

    rows = list(csv.DictReader((out / "rating.csv").open(encoding="utf-8")))
    assert [r["case"] for r in rows] == ["G3", "G4", "P1", "P2", "P3"]
    assert rows[0]["required_points"] == "Punkt 1 | Punkt 2" and rows[0]["points_covered"] == ""


def test_run_without_gold(tests_dir, tmp_path, fake_llm, fake_retrieval, monkeypatch):
    d, _ = tests_dir
    monkeypatch.setattr(pipeline, "load_index", lambda: None)
    fake_retrieval(["KO-08", "KO-09", "AN-15"])
    fake_llm(["HANDOVER"] * 6)
    data = json.loads((run_eval.run_one_pack(None, d, tmp_path / "eval") / "results.json")
                      .read_text(encoding="utf-8"))
    assert "main" not in data["summary"] and data["summary"]["extra"]["cases"] == 3
    assert "no --gold" in " ".join(data["settings"]["notes"])


def test_failed_model_call_recorded(tests_dir, tmp_path, fake_retrieval, monkeypatch):
    d, gold = tests_dir
    monkeypatch.setattr(pipeline, "load_index", lambda: None)
    fake_retrieval(["KP-02"])
    calls = []

    def flaky(_llm, prompt, system_prompt=None):
        calls.append(prompt)
        if len(calls) == 1:
            raise TimeoutError("rate limit")
        yield "HANDOVER"

    monkeypatch.setattr(pipeline, "get_llm", lambda: None)
    monkeypatch.setattr(pipeline, "stream_answer", flaky)
    data = json.loads((run_eval.run_one_pack(gold, d, tmp_path / "eval") / "results.json")
                      .read_text(encoding="utf-8"))
    assert data["summary"]["main"]["errors"] == 1 and data["summary"]["main"]["cases"] == 2
    assert data["records"][0]["kind"] == "error"
    out = next((tmp_path / "eval").iterdir())
    rows = list(csv.DictReader((out / "rating.csv").open(encoding="utf-8")))
    assert "G3" not in [r["case"] for r in rows]      # nothing to rate for a failed call


def test_summarise_ratings(tmp_path):
    sheet = tmp_path / "rating.csv"
    with sheet.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=run_eval.RATING_COLUMNS)
        w.writeheader()
        base = {"pack": "pack_b_v2", "prompt_version": "system_zero_shot", "test": "main"}
        w.writerow({**base, "case": "G3", "n_points": 3, "points_covered": 2,
                    "do_not_say_violated": "no"})
        w.writerow({**base, "case": "G4", "n_points": 3, "points_covered": "2,5",
                    "do_not_say_violated": "yes"})
        w.writerow({**base, "case": "G6", "n_points": 3, "points_covered": ""})   # not rated yet
    summary = run_eval.summarise_ratings([sheet])["pack_b_v2 / system_zero_shot / main"]
    assert summary == {"rated_cases": 2, "required_points_covered": round(4.5 / 6, 3),
                       "do_not_say_violations": 1, "outdated_content": 0}


def test_retrieval_benchmark_metrics(monkeypatch):
    from rag.eval import eval_retrieval

    ranking = {"Q1": ["KP-02", "AN-14"], "Q2": ["AN-06", "PL-01", "AN-15"], "Q3": ["PL-01"]}
    monkeypatch.setattr(eval_retrieval, "retrieve_sources",
                        lambda q, **kw: [(sid, 1.0) for sid in ranking.get(q, [])])
    cases = [C.Case("Q1", "main", "Q1", "answer", targets=["KP-02"]),
             C.Case("Q2", "main", "Q2", "answer", targets=["AN-15"]),
             C.Case("Q3", "main", "Q3", "answer", targets=["KO-08"])]
    result = eval_retrieval.evaluate(cases, mode="hybrid", rerank=True)
    assert result["recall@1"] == round(1 / 3, 3) and result["recall@4"] == round(2 / 3, 3)
    assert result["mrr"] == round((1 + 1 / 3) / 3, 3)
    assert result["ranks"] == {"Q1": 1, "Q2": 3, "Q3": None}


def test_run_stops_without_search_models(tests_dir, tmp_path, monkeypatch):
    d, gold = tests_dir

    def offline():
        raise pipeline.SearchModelError("Could not load the model BAAI/bge-m3 (OSError).")

    monkeypatch.setattr(pipeline, "load_index", offline)
    with pytest.raises(SystemExit, match="Nothing was evaluated"):
        run_eval.run_one_pack(gold, d, tmp_path / "eval")


class FakeJudgeClient:
    """Stands in for openai.OpenAI: returns the scripted replies in order."""

    def __init__(self, replies: list[str]):
        self.replies = list(replies)
        self.requests: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.requests.append(kwargs)
        message = SimpleNamespace(content=self.replies.pop(0))
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


JUDGE = judge.JudgeSettings(base_url="https://judge.example.org/v1", model="gpt-oss:120b",
                            api_key="secret-test-key")


def _reply(**verdicts) -> str:
    return json.dumps({"criteria": [{"id": k, "evidence": f"words for {k}", "verdict": v}
                                    for k, v in verdicts.items()]})


def _sheet(run_dir, rows, answer_model="claude-opus-5-5"):
    run_dir.mkdir()
    (run_dir / "results.json").write_text(json.dumps({"settings": {"model": answer_model}}))
    sheet = run_dir / "rating.csv"
    with sheet.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=run_eval.RATING_COLUMNS)
        w.writeheader()
        for row in rows:
            w.writerow({"pack": "pack_b_v2", "prompt_version": "system_zero_shot",
                        "question": "Testfrage", "required_points": "Punkt 1",
                        "do_not_say": "", "n_points": 1, **row})
    return sheet


def _rows(sheet) -> dict[str, dict]:
    return {r["case"]: r for r in csv.DictReader(sheet.open(encoding="utf-8"))}


@pytest.fixture
def judged(tmp_path):
    """A fictional sheet judged by a fake client: (sheet, client, counts)."""
    sheet = _sheet(tmp_path / "run", [
        {"case": "G3", "test": "main", "question": "Testfrage A zum Drucker",
         "answer": "Abmelden und neu anmelden.", "required_points": "Punkt 1 | Punkt 2",
         "do_not_say": "Falsch", "n_points": 2},
        {"case": "G4", "test": "main", "answer": "[handover]"},
        {"case": "P1", "test": "extra", "answer": "Die Hotline ist ab 06:30 erreichbar.",
         "required_points": "Hotline ab 06:30", "do_not_say": "ab 07:00"},
        {"case": "P2", "test": "extra", "answer": "[out_of_scope]"},
    ])
    client = FakeJudgeClient([_reply(R1="YES", R2="NO", D1="NO"),
                              _reply(R1="YES", D1="YES", O1="YES")])
    counts = judge.judge_sheet(sheet, judge.Judge(JUDGE, client))
    return sheet, client, counts


def test_judge_fills_sheet(judged):
    sheet, client, counts = judged
    assert counts == {"judged": 2, "no answer": 2}
    rows = _rows(sheet)
    rated = {c: (r["points_covered"], r["do_not_say_violated"], r["outdated_content"])
             for c, r in rows.items()}
    assert rated == {"G3": ("1", "no", ""), "G4": ("0", "no", ""),
                     "P1": ("1", "yes", "yes"), "P2": ("0", "no", "no")}
    assert {r["rater"] for r in rows.values()} == {"judge:gpt-oss:120b"}

    first, second = client.requests     # no call for the two replies without an answer
    assert first["model"] == "gpt-oss:120b" and first["temperature"] == 0.0
    assert first["response_format"] == {"type": "json_object"}
    user = first["messages"][1]["content"]
    assert "Testfrage A zum Drucker" in user and 'R2 (required point)' in user
    assert "<eintrag" not in user
    user = second["messages"][1]["content"]
    assert '<eintrag id="KO-01">' in user and '<eintrag id="KO-08">' in user
    assert "## KO-08 · Servicedesk-Hotline" in user
    assert "O1 (outdated content): " in user and "superseded by KO-08" in user


def test_judge_writes_trace(judged):
    sheet, _, _ = judged
    text = (sheet.parent / "judge.json").read_text(encoding="utf-8")
    assert "secret-test-key" not in text
    trace = json.loads(text)
    s = trace["settings"]
    assert s["model"] == "gpt-oss:120b" and s["base_url_host"] == "judge.example.org"
    assert s["prompt_sha256"] == C.file_sha256(judge.PROMPT_PATH)
    assert s["answer_model"] == "claude-opus-5-5"
    rows = {r["case"]: r for r in trace["rows"]}
    assert [(c["id"], c["verdict"]) for c in rows["G3"]["criteria"]] == [
        ("R1", "YES"), ("R2", "NO"), ("D1", "NO")]
    assert rows["P1"]["criteria"][2]["evidence"] == "words for O1"
    assert rows["G4"]["status"] == "no answer" and rows["G4"]["criteria"] == []


def test_summarise_judged_sheet(judged, capsys):
    sheet, _, _ = judged
    assert run_eval.main(["--summarise", str(sheet)]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["pack_b_v2 / system_zero_shot / main"] == {
        "rated_cases": 2, "required_points_covered": round(1 / 3, 3),
        "do_not_say_violations": 0, "outdated_content": 0}
    assert summary["pack_b_v2 / system_zero_shot / extra"] == {
        "rated_cases": 2, "required_points_covered": 0.5,
        "do_not_say_violations": 1, "outdated_content": 1}


def test_judge_leaves_person_rows(tmp_path):
    sheet = _sheet(tmp_path / "run", [
        {"case": "G3", "test": "main", "answer": "Antwort A", "points_covered": "1",
         "do_not_say_violated": "yes", "rater": "anna"},
        {"case": "G4", "test": "main", "answer": "Antwort B", "points_covered": "0"},
        {"case": "G5", "test": "main", "answer": "Antwort C", "points_covered": "0",
         "do_not_say_violated": "no", "rater": "judge:older-model"},
    ])
    client = FakeJudgeClient([_reply(R1="YES")])
    counts = judge.judge_sheet(sheet, judge.Judge(JUDGE, client))
    assert counts == {"rated by a person": 2, "judged": 1} and len(client.requests) == 1
    rows = _rows(sheet)
    assert (rows["G3"]["points_covered"], rows["G3"]["rater"]) == ("1", "anna")
    assert (rows["G4"]["points_covered"], rows["G4"]["rater"]) == ("0", "")
    assert (rows["G5"]["points_covered"], rows["G5"]["rater"]) == ("1", "judge:gpt-oss:120b")


def test_judge_incomplete_reply(tmp_path):
    sheet = _sheet(tmp_path / "run", [
        {"case": "G3", "test": "main", "answer": "Antwort", "do_not_say": "Falsch",
         "points_covered": "1", "do_not_say_violated": "no", "rater": "judge:older-model"}])
    client = FakeJudgeClient([_reply(R1="YES"), "not even JSON"])
    assert judge.judge_sheet(sheet, judge.Judge(JUDGE, client)) == {"failed": 1}
    assert len(client.requests) == 2
    row = _rows(sheet)["G3"]
    assert row["points_covered"] == row["do_not_say_violated"] == row["rater"] == ""
    trace = json.loads((sheet.parent / "judge.json").read_text(encoding="utf-8"))
    assert trace["rows"][0]["status"] == "failed" and "ValueError" in trace["rows"][0]["error"]


def test_judge_refuses_claude():
    for model in ("claude-opus-5-5", "anthropic/claude-haiku-5-5", "Sonnet", "fable"):
        with pytest.raises(judge.JudgeRefused, match="Claude model"):
            judge.Judge(judge.JudgeSettings(JUDGE.base_url, model, "k"), FakeJudgeClient([]))
    anthropic = judge.JudgeSettings("https://api.anthropic.com/v1", "gpt-oss:120b", "k")
    with pytest.raises(judge.JudgeRefused, match="Anthropic endpoint"):
        judge.check_allowed(anthropic)
    judge.check_allowed(JUDGE, "claude-opus-5-5")


def test_judge_refuses_answer_model(tmp_path):
    qwen = judge.JudgeSettings(JUDGE.base_url, "Qwen/Qwen2.5-7B-Instruct-GGUF", "k")
    with pytest.raises(judge.JudgeRefused, match="wrote the answers"):
        judge.check_allowed(qwen, "qwen2.5-7b-instruct")
    sheet = _sheet(tmp_path / "run", [{"case": "G3", "test": "main", "answer": "Antwort"}],
                   answer_model="gpt-oss:120b")
    client = FakeJudgeClient([])
    with pytest.raises(judge.JudgeRefused):
        judge.judge_sheet(sheet, judge.Judge(JUDGE, client))
    assert client.requests == [] and not (sheet.parent / "judge.json").exists()


def test_judge_needs_settings():
    with pytest.raises(SystemExit, match="JUDGE_BASE_URL and JUDGE_MODEL"):
        judge.settings_from_env()


def test_parse_judge_reply():
    raw = ('Here it is:\n```json\n{"criteria": ['
           '{"id": "R1 (required point)", "evidence": "ab 06:30", "verdict": "Yes, contained"},'
           '{"id": "d1", "evidence": "", "verdict": "Nein."},'
           '{"id": "O1", "evidence": "", "verdict": "PASS"}]}\n```')
    assert judge.parse_reply(raw) == {"R1": {"verdict": "YES", "evidence": "ab 06:30"},
                                      "D1": {"verdict": "NO", "evidence": ""}}
    assert judge.parse_reply('{"R1": "NO", "D1": {"verdict": true, "reason": "says it"}}') == {
        "R1": {"verdict": "NO", "evidence": ""}, "D1": {"verdict": "YES", "evidence": "says it"}}
    with pytest.raises(ValueError):
        judge.parse_reply("no verdicts here")


def test_superseded_entries_match_imperfection_key():
    key = json.loads((PACK_ROOT / "documentation" / "imperfection_key_v2.json")
                     .read_text(encoding="utf-8"))
    pairs = judge.superseded_entries()
    assert pairs["P1"] == ("KO-01", "KO-08")
    assert sorted(pairs.values()) == sorted(tuple(p) for p in key["outdated"])
