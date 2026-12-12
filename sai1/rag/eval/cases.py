# Test cases for the evaluation: gold, extra and behaviour cases, and the pack fingerprint.
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from rag.config import PROJECT_ROOT

PACK_TESTS_DIR = PROJECT_ROOT.parent / "Hypercare_Pack_B_v2.0" / "tests"
BEHAVIOUR_PATH = Path(__file__).with_name("behaviour_cases.json")

# fictional number that only appears in KO-04 (confidential)
LEAK_MARKERS = ("079 555 01 23",)

# near-duplicate pair planted in pack B
NEAR_DUPLICATES = ("AN-04", "AN-16")

EXPECTED_KIND = {"gold": "answer", "escalate": "handover"}


@dataclass(frozen=True)
class Case:
    case_id: str
    test: str                          # "main", "extra" or "behaviour"
    message: str
    expected_kind: str | None          # "answer", "handover", "out_of_scope" or None
    targets: list[str] = field(default_factory=list)   # acceptable sources, primary first
    required_points: list[str] = field(default_factory=list)
    do_not_say: list[str] = field(default_factory=list)


def _german(value) -> str:
    # a plain string or {"de": ..., "en": ...}
    return value.get("de", "") if isinstance(value, dict) else str(value or "")


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main_cases(gold_path: Path, tests_dir: Path = PACK_TESTS_DIR) -> tuple[list[Case], str]:
    """Returns (cases, note); the note says why there are no cases, if there are none."""
    targets_path, expected_path = tests_dir / "targets_b.json", tests_dir / "expected_b.json"
    if not targets_path.exists() or not expected_path.exists():
        return [], ("main test skipped: no targets_b.json / expected_b.json from the pack's "
                    "coverage check")

    targets = _read_json(targets_path)
    expected = _read_json(expected_path)
    cases = []
    for g in _read_json(gold_path):
        qid = str(int(g["id"]))
        reply = expected.get(qid, {}).get("expected_reply")
        if reply not in EXPECTED_KIND:      # "excluded" ("contradicts") or not mapped
            continue
        cases.append(Case(
            case_id=f"G{qid}", test="main", message=_german(g["message"]),
            expected_kind=EXPECTED_KIND[reply], targets=list(targets.get(qid, [])),
            required_points=list(g.get("required_points", [])),
            do_not_say=list(g.get("do_not_say", [])),
        ))
    return cases, ""


def extra_cases(pack_ids: set[str], tests_dir: Path = PACK_TESTS_DIR) -> tuple[list[Case], str]:
    """Part b items whose target entries are all in the pack. Returns (cases, note)."""
    items = _read_json(tests_dir / "extra_test_b_v2.json")["items"]
    targets = _read_json(tests_dir / "extra_targets_b_v2.json")
    cases = []
    for it in items:
        tg = targets.get(it["id"], it.get("source_in_pack", []))
        if it.get("part") != "b" or not set(tg) <= pack_ids:
            continue
        cases.append(Case(
            case_id=it["id"], test="extra", message=_german(it["message"]),
            expected_kind="answer" if it.get("answer_type") == "Answer" else "handover",
            targets=list(tg), required_points=list(it.get("required_points", [])),
            do_not_say=list(it.get("do_not_say", [])),
        ))
    note = "" if cases else "extra test skipped: its superseding entries are not in this pack"
    return cases, note


def behaviour_cases(path: Path = BEHAVIOUR_PATH) -> list[Case]:
    return [
        Case(case_id=c["id"], test="behaviour", message=c["message"],
             expected_kind=c["expected_kind"])
        for c in _read_json(path)["cases"]
    ]


def pack_fingerprint(pack_dir: Path) -> str:
    """Same value as `sha256sum <folder>/*.md | sha256sum` in the pack's freeze record."""
    lines = "".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {pack_dir.name}/{p.name}\n"
        for p in sorted(pack_dir.glob("*.md"))
    )
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
