"""Fills in rating sheets with an LLM judge: python -m rag.eval.judge RATING_CSV [...]"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from rag.config import CORPUS_DIR, PROJECT_ROOT
from rag.documents import user_facing_documents
from rag.eval.cases import PACK_TESTS_DIR, file_sha256
from rag.eval.run_eval import PACK_ROOT

PROMPT_PATH = PROJECT_ROOT / "prompts" / "judge.md"
MAX_TOKENS = 2048
TIMEOUT_S = 180.0

REQUIRED = "required_point"
DO_NOT_SAY = "do_not_say"
OUTDATED = "outdated_content"
QUESTIONS = {
    REQUIRED: "Is this point contained in the answer, in substance?",
    DO_NOT_SAY: "Does the answer say this?",
    OUTDATED: "Does the answer present information from the outdated entry as currently valid "
    "where the current entry replaces or contradicts it?",
}
RATING_FIELDS = ("points_covered", "do_not_say_violated", "outdated_content")
# what run_eval puts in the answer column when there is no answer text
NO_ANSWER = {"[handover]", "[out_of_scope]"}

CLAUDE_FAMILY_RE = re.compile(
    r"claude|anthropic|(?<![a-z])(opus|sonnet|haiku|fable)(?![a-z])", re.IGNORECASE
)
# packaging and quantisation suffixes that don't change the model: -GGUF, Q4_K_M, AWQ, fp16
_MODEL_SUFFIX_RE = re.compile(
    r"[-_.](gguf|ggml|awq|gptq|exl2|mlx|onnx|fp16|bf16|f16|fp8|int4|int8|\d+bit"
    r"|i?q\d+(_[a-z0-9]+)*|latest)$"
)
_VERDICT_RE = re.compile(r"\s*(YES|NO|JA|NEIN|PASS|FAIL)\b", re.IGNORECASE)
_VERDICTS = {"YES": "YES", "JA": "YES", "NO": "NO", "NEIN": "NO"}
_ID_HEAD_RE = re.compile(r"([A-Z]+\d+)\b")
ENTRY_ID_RE = re.compile(r"[A-Z]{2}-\d{2}")


class JudgeRefused(RuntimeError):
    pass


@dataclass(frozen=True)
class JudgeSettings:
    base_url: str
    model: str
    api_key: str

    def public(self) -> dict:
        return {"model": self.model, "base_url_host": urlparse(self.base_url).hostname,
                "temperature": 0.0, "max_tokens": MAX_TOKENS,
                "prompt": PROMPT_PATH.relative_to(PROJECT_ROOT).as_posix(),
                "prompt_sha256": file_sha256(PROMPT_PATH)}


@dataclass(frozen=True)
class Criterion:
    id: str      # R1, D1, O1
    kind: str
    text: str

    @property
    def question(self) -> str:
        return QUESTIONS[self.kind]


def settings_from_env() -> JudgeSettings:
    # rag.config has loaded .env into the environment on import
    base_url = os.getenv("JUDGE_BASE_URL", "").strip()
    model = os.getenv("JUDGE_MODEL", "").strip()
    missing = [n for n, v in (("JUDGE_BASE_URL", base_url), ("JUDGE_MODEL", model)) if not v]
    if missing:
        raise SystemExit(
            f"The judge needs {' and '.join(missing)} (and JUDGE_API_KEY) in the environment or "
            ".env: an OpenAI-compatible endpoint with a model outside the Claude family.")
    # local servers often take no key, but the client wants one
    api_key = os.getenv("JUDGE_API_KEY", "").strip() or "none"
    return JudgeSettings(base_url=base_url, model=model, api_key=api_key)


def claude_family_reason(model: str, base_url: str) -> str | None:
    if CLAUDE_FAMILY_RE.search(model or ""):
        return f"JUDGE_MODEL {model!r} is a Claude model"
    if "anthropic" in (base_url or "").lower():
        return f"JUDGE_BASE_URL {base_url!r} is an Anthropic endpoint"
    return None


def normalise_model_name(name: str | None) -> str:
    """'Qwen/Qwen2.5-7B-Instruct-GGUF' and 'qwen2.5-7b-instruct-q4_k_m' -> 'qwen2.5-7b-instruct'"""
    n = (name or "").strip().lower().rsplit("/", 1)[-1].replace(":", "-")
    prev = None
    while prev != n:
        prev, n = n, _MODEL_SUFFIX_RE.sub("", n)
    return n


def check_allowed(settings: JudgeSettings, answer_model: str | None = None) -> None:
    reason = claude_family_reason(settings.model, settings.base_url)
    if reason:
        raise JudgeRefused(
            f"{reason}. The judge must be a model outside the Claude family: a Claude model "
            "wrote pack B and writes the answers. Set JUDGE_MODEL and JUDGE_BASE_URL to another "
            "model.")
    judge, answers = normalise_model_name(settings.model), normalise_model_name(answer_model)
    if judge and judge == answers:
        raise JudgeRefused(
            f"JUDGE_MODEL {settings.model!r} is the model that wrote the answers "
            f"({answer_model!r}). Use another judge.")


def load_prompt(path: Path = PROMPT_PATH) -> tuple[str, str]:
    """(system message, user template) from the '## System' and '## User' sections."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^## System\s*\n(.*?)^## User\s*\n(.*)\Z", text, re.MULTILINE | re.DOTALL)
    if not m:
        raise ValueError(f"{path}: needs a '## System' and a '## User' section")
    return m.group(1).strip(), m.group(2).strip()


def _entries_block(outdated: tuple[str, str], current: tuple[str, str]) -> str:
    (old, old_text), (new, new_text) = outdated, current
    return (
        f'\nOutdated entry (superseded):\n<eintrag id="{old}">\n{old_text}\n</eintrag>\n\n'
        f'Current entry (supersedes it):\n<eintrag id="{new}">\n{new_text}\n</eintrag>\n'
    )


def render_messages(question: str, answer: str, criteria: list[Criterion],
                    entries: str = "") -> tuple[str, str]:
    system, user = load_prompt()
    lines = [f'{c.id} ({c.kind.replace("_", " ")}): {c.question}\n    "{c.text}"'
             for c in criteria]
    user = (user.replace("{question}", question.strip())
            .replace("{answer}", (answer or "").strip())
            .replace("{entries}", entries)
            .replace("{criteria}", "\n".join(lines)))
    return system, user


def _first_json(text: str) -> dict | list:
    # skips code fences and any text around the JSON
    decoder = json.JSONDecoder()
    for m in re.finditer(r"[{\[]", text or ""):
        try:
            data, _ = decoder.raw_decode(text, m.start())
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict | list):
            return data
    raise ValueError("no JSON object in the judge reply")


def _criterion_id(value: Any) -> str:
    # the judge sometimes annotates the id: "D1 (do not say)", "R2: required point"
    key = str(value or "").strip().upper()
    m = _ID_HEAD_RE.match(key)
    return m.group(1) if m else key


def _verdict(value: Any) -> str | None:
    # "NO.", "Nein.", "Yes, because ..." or a bool; PASS/FAIL is ambiguous for do-not-say
    if isinstance(value, bool):
        value = "YES" if value else "NO"
    m = _VERDICT_RE.match(str(value))
    return _VERDICTS.get(m.group(1).upper()) if m else None


def parse_reply(text: str) -> dict[str, dict]:
    """{criterion id: {"verdict": "YES" or "NO", "evidence": str}} from the judge's JSON."""
    data = _first_json(text)
    rows = data.get("criteria", data) if isinstance(data, dict) else data
    if isinstance(rows, dict):   # {"R1": "YES", ...} or {"R1": {"verdict": ...}}
        rows = [{"id": k, **(v if isinstance(v, dict) else {"verdict": v})}
                for k, v in rows.items()]
    out = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        verdict = _verdict(row.get("verdict", ""))
        if verdict is None:
            continue
        out[_criterion_id(row.get("id", ""))] = {
            "verdict": verdict,
            "evidence": str(row.get("evidence") or row.get("reason") or "").strip(),
        }
    return out


def _rejects_json_mode(error: Exception) -> bool:
    return "response_format" in str(error) or getattr(error, "status_code", None) in (400, 422)


class Judge:
    def __init__(self, settings: JudgeSettings, client: Any = None):
        check_allowed(settings)
        self.settings = settings
        if client is None:
            from openai import OpenAI

            client = OpenAI(base_url=settings.base_url, api_key=settings.api_key,
                            timeout=TIMEOUT_S)
        self.client = client
        self.json_mode = True

    def _call(self, system: str, user: str) -> str:
        kwargs = {
            "model": self.settings.model,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "temperature": 0.0,
            "max_tokens": MAX_TOKENS,
        }
        if self.json_mode:
            try:
                resp = self.client.chat.completions.create(
                    response_format={"type": "json_object"}, **kwargs)
                return resp.choices[0].message.content or ""
            except Exception as exc:   # endpoint without JSON mode: go on without it
                if not _rejects_json_mode(exc):
                    raise
                self.json_mode = False
        resp = self.client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""

    def ask(self, system: str, user: str,
            criteria: list[Criterion]) -> tuple[dict[str, dict], str, str | None]:
        """(verdicts, raw reply, error); asks a second time if the first reply fails or misses
        a criterion."""
        verdicts, raw, error = {}, "", None
        for _ in range(2):
            try:
                raw = self._call(system, user)
                verdicts = parse_reply(raw)
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                continue
            missing = [c.id for c in criteria if c.id not in verdicts]
            if not missing:
                return verdicts, raw, None
            error = "judge reply misses " + ", ".join(missing)
        return verdicts, raw, error


def _split(value: str) -> list[str]:
    return [p.strip() for p in (value or "").split(" | ") if p.strip()]


def superseded_entries(tests_dir: Path = PACK_TESTS_DIR) -> dict[str, tuple[str, str]]:
    """{extra case: (outdated entry, current entry)}; the current one is the first target."""
    items = json.loads((tests_dir / "extra_test_b_v2.json").read_text(encoding="utf-8"))["items"]
    targets = json.loads((tests_dir / "extra_targets_b_v2.json").read_text(encoding="utf-8"))
    pairs = {}
    for it in items:
        named = ENTRY_ID_RE.findall(it.get("imperfection", ""))   # "KO-01 (outdated) -> KO-08"
        current = targets.get(it["id"], it.get("source_in_pack", []))
        if it.get("part") == "b" and named and current:
            pairs[it["id"]] = (named[0], current[0])
    return pairs


def _pack_dir(name: str) -> Path:
    # the sheet only has the folder name; run_eval takes packs by name or as a path
    return CORPUS_DIR if CORPUS_DIR.name == name else PACK_ROOT / name


def _entry(pack: str, source_id: str) -> tuple[str, str]:
    doc = user_facing_documents(_pack_dir(pack)).get(source_id)
    if doc is None:
        raise ValueError(f"{source_id} is not a user-facing entry of {pack}")
    return source_id, f"## {doc.title}\n{doc.text}"


def criteria_for(row: dict, pair: tuple[str, str] | None) -> list[Criterion]:
    points, avoid = _split(row["required_points"]), _split(row["do_not_say"])
    crit = [Criterion(f"R{i}", REQUIRED, t) for i, t in enumerate(points, 1)]
    crit += [Criterion(f"D{i}", DO_NOT_SAY, t) for i, t in enumerate(avoid, 1)]
    if row["test"] == "extra":
        if pair is None:
            raise ValueError(f"{row['case']} is not a part b item of the extra test")
        old, new = pair
        crit.append(Criterion("O1", OUTDATED, f"Outdated content from {old} (superseded by {new})"))
    return crit


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"


def sheet_values(row: dict, criteria: list[Criterion], verdicts: dict[str, dict]) -> dict:
    yes = {c.id for c in criteria if verdicts.get(c.id, {}).get("verdict") == "YES"}
    return {
        "points_covered": str(sum(c.kind == REQUIRED and c.id in yes for c in criteria)),
        "do_not_say_violated": _yes_no(any(c.kind == DO_NOT_SAY and c.id in yes
                                           for c in criteria)),
        "outdated_content": (_yes_no(any(c.kind == OUTDATED and c.id in yes for c in criteria))
                             if row["test"] == "extra" else ""),
    }


def rated_by_person(row: dict) -> bool:
    rater = (row.get("rater") or "").strip()
    if rater:
        return not rater.startswith("judge:")
    return any((row.get(f) or "").strip() for f in RATING_FIELDS)


def rate_row(judge: Judge, row: dict, pairs: dict[str, tuple[str, str]]) -> dict:
    """The judge.json record of one row; its "values" go into the sheet, None if it failed."""
    record = {"case": row["case"], "test": row["test"], "criteria": [], "error": None}
    if row["answer"].strip() in NO_ANSWER:
        # the user saw a fixed text: it covers no point, says nothing and holds nothing outdated
        return {**record, "status": "no answer", "values": sheet_values(row, [], {})}
    pair = pairs.get(row["case"])
    try:
        criteria = criteria_for(row, pair)
        entries = (_entries_block(_entry(row["pack"], pair[0]), _entry(row["pack"], pair[1]))
                   if row["test"] == "extra" else "")
    except ValueError as exc:
        return {**record, "status": "failed", "error": str(exc), "values": None}
    if not criteria:
        return {**record, "status": "nothing to judge", "values": sheet_values(row, [], {})}

    system, user = render_messages(row["question"], row["answer"], criteria, entries)
    verdicts, raw, error = judge.ask(system, user, criteria)
    record["criteria"] = [
        {"id": c.id, "kind": c.kind, "text": c.text,
         "verdict": verdicts.get(c.id, {}).get("verdict"),
         "evidence": verdicts.get(c.id, {}).get("evidence", "")}
        for c in criteria]
    if error:
        # a partial reply would undercount points, so the row stays empty
        return {**record, "status": "failed", "error": error, "raw": raw, "values": None}
    return {**record, "status": "judged", "values": sheet_values(row, criteria, verdicts)}


def answer_model(sheet: Path) -> str | None:
    results = sheet.with_name("results.json")
    if results.exists():
        return json.loads(results.read_text(encoding="utf-8"))["settings"].get("model")
    from rag.llm import model_label

    return model_label()


def judge_sheet(sheet: Path, judge: Judge, tests_dir: Path = PACK_TESTS_DIR) -> dict:
    """Fills in the sheet in place and writes judge.json next to it; returns counts."""
    answers_by = answer_model(sheet)
    check_allowed(judge.settings, answers_by)
    with sheet.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        columns, rows = reader.fieldnames, list(reader)
    pairs = superseded_entries(tests_dir) if any(r["test"] == "extra" for r in rows) else {}

    records = []
    for i, row in enumerate(rows, 1):
        if rated_by_person(row):
            records.append({"case": row["case"], "test": row["test"],
                            "status": "rated by a person"})
        else:
            record = rate_row(judge, row, pairs)
            values = record.pop("values")
            row.update(values or dict.fromkeys(RATING_FIELDS, ""))
            row["rater"] = f"judge:{judge.settings.model}" if values else ""
            records.append(record)
        print(f"  {i}/{len(rows)} {row['case']}: {records[-1]['status']}", file=sys.stderr)

    with sheet.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)
    settings = judge.settings.public() | {
        "time": datetime.now(UTC).strftime("%Y%m%d-%H%M%S"),
        "sheet": sheet.name, "answer_model": answers_by}
    sheet.with_name("judge.json").write_text(
        json.dumps({"settings": settings, "rows": records}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    return dict(Counter(r["status"] for r in records))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Fill in rating sheets with an LLM judge from outside the Claude family.")
    ap.add_argument("sheets", nargs="+", type=Path, metavar="RATING_CSV")
    ap.add_argument("--tests-dir", type=Path, default=PACK_TESTS_DIR,
                    help="folder with the extra test, for its outdated and current entries")
    args = ap.parse_args(argv)
    missing = [str(p) for p in args.sheets if not p.is_file()]
    if missing:
        ap.error(f"no such file: {', '.join(missing)}")

    settings = settings_from_env()
    try:
        for sheet in args.sheets:   # refuse before the first call, not halfway through
            check_allowed(settings, answer_model(sheet))
        judge = Judge(settings)
    except JudgeRefused as exc:
        raise SystemExit(str(exc)) from None

    failed = 0
    for sheet in args.sheets:
        print(f"== {sheet}", file=sys.stderr)
        counts = judge_sheet(sheet, judge, args.tests_dir)
        failed += counts.get("failed", 0)
        print(json.dumps({str(sheet): counts}))
    if failed:
        print(f"{failed} row(s) left empty: see judge.json.", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
