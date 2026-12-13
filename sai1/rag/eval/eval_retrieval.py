"""Retrieval benchmark: recall@k, MRR and latency per search set-up, with and without HyDE.

Usage: python -m rag.eval.eval_retrieval [--gold PATH/TO/gold.json] [--no-hyde]
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

from rag import hyde
from rag.config import (
    HYDE_MODEL_NAME,
    HYDE_PROMPT_PATH,
    HYDE_PROMPT_VERSION,
    REDACT_ENABLED,
    TOP_SOURCES,
)
from rag.documents import load_documents
from rag.eval.cases import PACK_TESTS_DIR, extra_cases, file_sha256, main_cases
from rag.pipeline import retrieve_sources
from rag.redaction import redact

SET_UPS = [(mode, rerank) for mode in ("dense", "hybrid") for rerank in (False, True)]


def _question(case) -> str:
    return redact(case.message) if REDACT_ENABLED else case.message


def write_drafts(cases) -> dict[str, hyde.Draft]:
    """One draft per case, reused by all HyDE rows."""
    return {case.case_id: hyde.draft_for(_question(case)) for case in cases}


def evaluate(cases, mode: str, rerank: bool, drafts: dict[str, hyde.Draft] | None = None) -> dict:
    """One result row. With drafts, a case whose draft failed uses the question, like the app."""
    retrieve_sources("warm-up", mode=mode, rerank=rerank)  # load the models before timing
    ranks, latencies = [], []
    for case in cases:
        draft = drafts[case.case_id].text if drafts else None
        search = {"dense_text": draft} if draft else {}
        t0 = time.perf_counter()
        ranked = [sid for sid, _ in
                  retrieve_sources(_question(case), mode=mode, rerank=rerank, **search)]
        latencies.append((time.perf_counter() - t0) * 1000)
        ranks.append(next((i for i, sid in enumerate(ranked, 1) if sid in case.targets), None))
    n = len(ranks)

    def hits_at(k: int) -> float:
        return round(sum(1 for r in ranks if r and r <= k) / n, 3)

    return {
        "mode": mode, "rerank": rerank, "hyde": drafts is not None, "cases": n,
        "recall@1": hits_at(1), f"recall@{TOP_SOURCES}": hits_at(TOP_SOURCES),
        "mrr": round(sum(1 / r for r in ranks if r) / n, 3),
        # search only, without the draft call
        "latency_ms_median": round(statistics.median(latencies), 1),
        "ranks": {c.case_id: r for c, r in zip(cases, ranks, strict=True)},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Retrieval benchmark (recall@k, MRR, latency).")
    ap.add_argument("--gold", type=Path, help="gold.json, for the main test")
    ap.add_argument("--tests-dir", type=Path, default=PACK_TESTS_DIR)
    ap.add_argument("--no-hyde", action="store_true",
                    help="leave out the HyDE rows (no request to the draft model)")
    args = ap.parse_args()

    cases, notes = [], []
    if args.gold:
        main, note = main_cases(args.gold, args.tests_dir)
        cases += main
        notes += [note] if note else []
    else:
        notes.append("Main test skipped: no --gold given, so only the extra cases are scored.")
    extra, note = extra_cases(set(load_documents()), args.tests_dir)
    cases += extra
    notes += [note] if note else []
    cases = [c for c in cases if c.targets]  # "not covered" questions have no target
    if not cases:
        raise SystemExit("No cases with target entries. " + " ".join(notes))

    results = [evaluate(cases, mode, rerank) for mode, rerank in SET_UPS]
    output = {"notes": notes, "results": results}

    reason = "--no-hyde was given" if args.no_hyde else hyde.unavailable()
    drafts = {} if reason else write_drafts(cases)
    if not reason and not any(d.text for d in drafts.values()):
        reason = "no draft could be written (see the messages above)"
    if reason:
        notes.append(f"HyDE rows skipped: {reason}.")
    else:
        results += [evaluate(cases, mode, rerank, drafts) for mode, rerank in SET_UPS]
        output["hyde"] = {
            "model": HYDE_MODEL_NAME,
            "prompt_version": HYDE_PROMPT_VERSION,
            "prompt_sha256": file_sha256(HYDE_PROMPT_PATH),
            "draft_ms_median": round(
                statistics.median(d.latency_s for d in drafts.values()) * 1000, 1),
            # these were searched with the plain question
            "fallbacks": [cid for cid, d in drafts.items() if not d.text],
        }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
