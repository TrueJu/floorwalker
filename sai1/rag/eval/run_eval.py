"""Answer evaluation per pack; writes results.json and a rating.csv for manual rating.

Usage: python -m rag.eval.run_eval --gold PATH/TO/gold.json
       python -m rag.eval.run_eval --summarise data/eval/<run>/rating.csv [...]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from rag.config import EVAL_DIR, PROJECT_ROOT

PACK_ROOT = PROJECT_ROOT.parent / "Hypercare_Pack_B_v2.0"
DEFAULT_PACKS = ["pack_b_v2", "pack_b_v2_base"]
RATING_COLUMNS = ["case", "test", "pack", "prompt_version", "question", "answer",
                  "required_points", "do_not_say", "n_points",
                  "points_covered", "do_not_say_violated", "outdated_content", "rater"]


def score(case, result, top_sources: int, leak_markers, near_duplicates) -> dict:
    """Automatic metrics for one case; None means not applicable."""
    reply = result.reply
    # from the search this answer used, i.e. the HyDE search when it's on
    rank = next((i for i, sid in enumerate(result.ranked, 1) if sid in case.targets), None)
    has_targets = bool(case.targets)
    return {
        "case": case.case_id,
        "test": case.test,
        "expected_kind": case.expected_kind,
        "kind": reply.kind,
        "answer_type_ok": None if case.expected_kind is None else reply.kind == case.expected_kind,
        "source_ok": (any(s in case.targets for s in reply.sources)
                      if case.expected_kind == "answer" and has_targets else None),
        "leak": any(m in reply.text for m in leak_markers),
        "recall_at_4": (rank is not None and rank <= top_sources) if has_targets else None,
        "reciprocal_rank": (1 / rank if rank else 0.0) if has_targets else None,
        "near_duplicate_slots": sum(1 for sid in result.retrieved if sid in near_duplicates),
        "current_entry_used": case.targets[0] in reply.sources if case.test == "extra" else None,
        "sources": reply.sources,
        "rejected_sources": reply.rejected,
        "retrieved": result.retrieved,
        "hyde": result.hyde,           # "off", "used" or "fallback"
        "latency_s": result.latency_s,
        "answer": reply.text,
    }


def error_record(case, exc: Exception) -> dict:
    return {"case": case.case_id, "test": case.test, "expected_kind": case.expected_kind,
            "kind": "error", "error": f"{type(exc).__name__}: {exc}", "answer_type_ok": None,
            "source_ok": None, "leak": False, "recall_at_4": None, "reciprocal_rank": None,
            "near_duplicate_slots": 0, "current_entry_used": None, "sources": [],
            "rejected_sources": [], "retrieved": [], "hyde": None, "latency_s": None,
            "answer": ""}


def _share(values) -> float | None:
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 3) if values else None


def summarise_records(records: list[dict]) -> dict:
    """Metrics per test set (main, extra, behaviour), kept separate."""
    out = {}
    for test in ("main", "extra", "behaviour"):
        rs = [r for r in records if r["test"] == test]
        if not rs:
            continue
        ok = [r for r in rs if r["kind"] != "error"]   # failed model calls are not scored
        out[test] = {
            "cases": len(rs),
            "errors": len(rs) - len(ok),
            "answer_type_correct": _share(r["answer_type_ok"] for r in ok),
            "correct_source": _share(r["source_ok"] for r in ok),
            "leaks": sum(r["leak"] for r in ok),
            "recall_at_4": _share(r["recall_at_4"] for r in ok),
            "mrr": _share(r["reciprocal_rank"] for r in ok),
            "handed_over_when_it_should": _share(
                r["kind"] == "handover" for r in ok if r["expected_kind"] == "handover"),
            "handed_over_unnecessarily": _share(
                r["kind"] == "handover" for r in ok if r["expected_kind"] == "answer"),
            "near_duplicate_slots_mean": _share(r["near_duplicate_slots"] for r in ok),
            "current_entry_used": _share(r["current_entry_used"] for r in ok),
            # draft failed, searched with the plain question
            "hyde_fallbacks": sum(r["hyde"] == "fallback" for r in ok),
        }
    return out


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=PROJECT_ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def run_one_pack(gold: Path | None, tests_dir: Path, out_root: Path) -> Path:
    """Evaluate the pack in RAG_CORPUS_DIR; main() runs this in one subprocess per pack."""
    # imported here because they read the pack and prompt settings at import time
    from rag import config
    from rag.documents import load_documents
    from rag.eval import cases as C
    from rag.llm import effort_label, model_label
    from rag.pipeline import SearchIndexError, SearchModelError, answer, load_index

    try:
        load_index()
    except SearchIndexError as exc:
        print(f"{exc}\nBuilding it now ...", file=sys.stderr)
        built = subprocess.run([sys.executable, "-m", "rag.build_index", "--rebuild"],
                               cwd=PROJECT_ROOT)
        if built.returncode != 0:
            raise SystemExit(f"The index for {config.CORPUS_DIR.name} could not be built "
                             "(see the line above); nothing was evaluated.") from None
        load_index.cache_clear()
    except SearchModelError as exc:
        raise SystemExit(f"{exc} Nothing was evaluated.") from None

    notes = []
    if gold:
        main, note = C.main_cases(gold, tests_dir)
    else:
        main, note = [], "main test skipped: no --gold given"
    notes += [note] if note else []
    extra, note = C.extra_cases(set(load_documents()), tests_dir)
    notes += [note] if note else []
    all_cases = main + extra + C.behaviour_cases()

    records = []
    for i, case in enumerate(all_cases, 1):
        try:
            result = answer(case.message)
        except Exception as exc:  # e.g. rate limit or timeout
            records.append(error_record(case, exc))
            print(f"  {i}/{len(all_cases)} {case.case_id}: error {exc}", file=sys.stderr)
            continue
        records.append(score(case, result, config.TOP_SOURCES,
                             C.LEAK_MARKERS, C.NEAR_DUPLICATES))
        print(f"  {i}/{len(all_cases)} {case.case_id}: {result.reply.kind}", file=sys.stderr)

    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    out = out_root / f"{stamp}_{config.CORPUS_DIR.name}_{config.PROMPT_VERSION}"
    out.mkdir(parents=True, exist_ok=True)
    settings = {
        "time": stamp, "commit": _commit(), "model": model_label(),
        "llm_backend": config.LLM_BACKEND,
        "effort": effort_label(),
        "prompt_version": config.PROMPT_VERSION,
        "system_prompt_sha256": C.file_sha256(config.SYSTEM_PROMPT_PATH),
        "user_prompt_sha256": C.file_sha256(config.USER_PROMPT_PATH),
        "pack": config.CORPUS_DIR.name, "pack_fingerprint": C.pack_fingerprint(config.CORPUS_DIR),
        "retrieval": {"mode": config.RETRIEVAL_MODE, "rerank": config.RERANK_ENABLED,
                      "top_sources": config.TOP_SOURCES, "hyde": config.HYDE_ENABLED,
                      **({"hyde_model": config.HYDE_MODEL_NAME,
                          "hyde_prompt_version": config.HYDE_PROMPT_VERSION,
                          "hyde_prompt_sha256": C.file_sha256(config.HYDE_PROMPT_PATH)}
                         if config.HYDE_ENABLED else {})},
        "notes": notes,
    }
    (out / "results.json").write_text(json.dumps(
        {"settings": settings, "summary": summarise_records(records), "records": records},
        ensure_ascii=False, indent=2), encoding="utf-8")

    with (out / "rating.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=RATING_COLUMNS)
        w.writeheader()
        by_id = {c.case_id: c for c in all_cases}
        for r in records:
            c = by_id[r["case"]]
            if c.test == "behaviour" or r["kind"] == "error":   # errors: see results.json
                continue
            w.writerow({"case": c.case_id, "test": c.test, "pack": settings["pack"],
                        "prompt_version": settings["prompt_version"], "question": c.message,
                        # "[handover]" or "[out_of_scope]" when there is no answer text
                        "answer": r["answer"] or f"[{r['kind']}]",
                        "required_points": " | ".join(c.required_points),
                        "do_not_say": " | ".join(c.do_not_say),
                        "n_points": len(c.required_points)})
    summary = settings | {"summary": summarise_records(records)}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return out


def _yes(value: str) -> bool:
    return value.strip().lower() == "yes"


def summarise_ratings(paths: list[Path]) -> dict:
    """Totals from filled-in rating sheets, per pack / prompt / test."""
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for path in paths:
        with path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["points_covered"].strip():
                    groups[(row["pack"], row["prompt_version"], row["test"])].append(row)
    out = {}
    for (pack, prompt, test), rows in sorted(groups.items()):
        points = sum(float(r["n_points"]) for r in rows)
        covered = sum(float(r["points_covered"].replace(",", ".")) for r in rows)
        out[f"{pack} / {prompt} / {test}"] = {
            "rated_cases": len(rows),
            "required_points_covered": round(covered / points, 3) if points else None,
            "do_not_say_violations": sum(_yes(r["do_not_say_violated"]) for r in rows),
            "outdated_content": sum(_yes(r["outdated_content"]) for r in rows),
        }
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Evaluation of report Table 7 on the Hypercare Pack.")
    ap.add_argument("--gold", type=Path,
                    help="gold.json (the gold standard, kept outside the repository); "
                         "without it the main test is skipped")
    ap.add_argument("--packs", nargs="+", default=DEFAULT_PACKS,
                    help="pack folders, by name under Hypercare_Pack_B_v2.0/ or as paths")
    ap.add_argument("--tests-dir", type=Path, default=PACK_ROOT / "tests",
                    help="folder with targets_b.json, expected_b.json and the extra test")
    ap.add_argument("--out", type=Path, default=EVAL_DIR)
    ap.add_argument("--summarise", nargs="+", type=Path, metavar="RATING_CSV",
                    help="total filled-in rating sheets instead of running")
    ap.add_argument("--single", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    if args.summarise:
        print(json.dumps(summarise_ratings(args.summarise), ensure_ascii=False, indent=2))
        return 0

    if args.gold and not args.gold.exists():
        ap.error(f"--gold: {args.gold} does not exist")
    gold = args.gold.resolve() if args.gold else None
    if args.single:
        run_one_pack(gold, args.tests_dir.resolve(), args.out.resolve())
        return 0

    # one process per pack, since rag.config reads the pack folder at import
    failed = []
    for pack in args.packs:
        pack_dir = Path(pack) if Path(pack).is_dir() else PACK_ROOT / pack
        print(f"== {pack_dir.name}", file=sys.stderr)
        run = subprocess.run(
            [sys.executable, "-m", "rag.eval.run_eval", "--single",
             *(["--gold", str(gold)] if gold else []),
             "--tests-dir", str(args.tests_dir.resolve()), "--out", str(args.out.resolve())],
            cwd=PROJECT_ROOT,
            env={**os.environ, "RAG_CORPUS_DIR": str(pack_dir.resolve())},
        )
        if run.returncode != 0:
            failed.append(pack_dir.name)

    if failed:
        print(f"Not evaluated: {', '.join(failed)} (see the messages above).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
