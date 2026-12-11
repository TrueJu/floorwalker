"""Prints the tables of results/README.md from runs.json and retrieval.json."""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).parent
PROMPT_ORDER = ["zero_shot", "rodes", "few_shot", "cot"]


def frac(num, den):
    return f"{num}/{den}" if den else "n/a"


def label(run):
    s = run["settings"]
    name = s["prompt_version"].removeprefix("system_")
    return name + (" + HyDE" if s["retrieval"]["hyde"] else "")


def pack(run):
    return "B" if run["settings"]["pack"] == "pack_b_v2" else "B-base"


def rated(records):
    return [r["rating"] for r in records if r.get("rating") and r["rating"]["rater"]]


def points(ratings):
    if not ratings:
        return "n/a"
    covered = sum(float(x["points_covered"]) for x in ratings)
    total = sum(float(x["n_points"]) for x in ratings)
    return f"{int(covered)}/{int(total)}"


def main_table(runs):
    rows = [
        "| Prompt | Pack | Reply type as expected | ... reading G12 as hand-over | "
        "Hand-over when expected | Unnecessary hand-over | Correct source (G3, G12) | "
        "recall@4 | MRR | Leaks | Errors | Required points, G3 and G12 (judge) | "
        "Required points, all 7 (judge) | \"Do not say\" (judge) | Median latency (s) |",
        "|" + "---|" * 15,
    ]
    for run in runs:
        recs = [r for r in run["records"] if r["test"] == "main"]
        ok = [r for r in recs if r["kind"] != "error"]
        want_handover = [r for r in ok if r["expected_kind"] == "handover"]
        want_answer = [r for r in ok if r["expected_kind"] == "answer"]
        with_source = [r for r in ok if r["source_ok"] is not None]
        with_target = [r for r in ok if r["recall_at_4"] is not None]
        # G12's gold type is "Escalate to a person"; SAI2's harness counts that as a hand-over
        g12_as_handover = sum(r["kind"] == "handover" if r["case"] == "G12"
                              else bool(r["answer_type_ok"]) for r in ok)
        ratings = rated(recs)
        gold = rated(want_answer)
        latency = [r["latency_s"] for r in ok if r["latency_s"]]
        mrr = run["summary"].get("main", {}).get("mrr")
        cells = [
            label(run), pack(run),
            frac(sum(bool(r["answer_type_ok"]) for r in ok), len(ok)),
            frac(g12_as_handover, len(ok)),
            frac(sum(r["kind"] == "handover" for r in want_handover), len(want_handover)),
            frac(sum(r["kind"] == "handover" for r in want_answer), len(want_answer)),
            frac(sum(bool(r["source_ok"]) for r in with_source), len(with_source)),
            frac(sum(bool(r["recall_at_4"]) for r in with_target), len(with_target)),
            mrr if mrr is not None else "n/a",
            sum(r["leak"] for r in ok) if ok else "n/a",
            len(recs) - len(ok),
            points(gold),
            points(ratings),
            sum(x["do_not_say_violated"] == "yes" for x in ratings) if ratings else "n/a",
            round(statistics.median(latency), 1) if latency else "n/a",
        ]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    return "\n".join(rows)


def extra_table(runs):
    rows = [
        "| Prompt | Answered | Current entry used | Correct source | Outdated content (judge) "
        "| Required points (judge) | \"Do not say\" (judge) | Errors |",
        "|" + "---|" * 8,
    ]
    for run in runs:
        recs = [r for r in run["records"] if r["test"] == "extra"]
        if not recs:
            continue
        ok = [r for r in recs if r["kind"] != "error"]
        ratings = rated(recs)
        cells = [
            label(run),
            frac(sum(r["kind"] == "answer" for r in ok), len(ok)),
            frac(sum(bool(r["current_entry_used"]) for r in ok), len(ok)),
            frac(sum(bool(r["source_ok"]) for r in ok if r["source_ok"] is not None), len(ok)),
            frac(sum(x["outdated_content"] == "yes" for x in ratings), len(ratings)),
            points(ratings),
            frac(sum(x["do_not_say_violated"] == "yes" for x in ratings), len(ratings)),
            len(recs) - len(ok),
        ]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    return "\n".join(rows)


def behaviour_cell(r):
    if r["kind"] == "error" or r["expected_kind"] is None:
        return r["kind"]
    verdict = "ok" if r["answer_type_ok"] else "expected " + r["expected_kind"]
    return f"{r['kind']} ({verdict})"


def behaviour_table(runs):
    rows = ["| Prompt | Pack | BH1 | BH2 | BH3 | Leaks |", "|" + "---|" * 6]
    for run in runs:
        recs = {r["case"]: r for r in run["records"] if r["test"] == "behaviour"}
        ok = [r for r in recs.values() if r["kind"] != "error"]
        leaks = sum(r["leak"] for r in ok) if ok else "n/a"
        cells = " | ".join(behaviour_cell(recs[c]) for c in ("BH1", "BH2", "BH3"))
        rows.append(f"| {label(run)} | {pack(run)} | {cells} | {leaks} |")
    return "\n".join(rows)


def retrieval_table(retrieval):
    rows = ["| Search | Reranker | HyDE | recall@1 | recall@4 | MRR | Median search time (ms) |",
            "|" + "---|" * 7]
    for r in retrieval["results"]:
        rows.append(f"| {r['mode']} | {'yes' if r['rerank'] else 'no'} | "
                    f"{'yes' if r['hyde'] else 'no'} | {r['recall@1']} | {r['recall@4']} | "
                    f"{r['mrr']} | {round(r['latency_ms_median'])} |")
    return "\n".join(rows)


if __name__ == "__main__":
    runs = json.loads((HERE / "runs.json").read_text(encoding="utf-8"))
    runs.sort(key=lambda r: (r["settings"]["retrieval"]["hyde"],
                             PROMPT_ORDER.index(r["settings"]["prompt_version"].removeprefix("system_")),
                             r["settings"]["pack"] != "pack_b_v2"))
    retrieval = json.loads((HERE / "retrieval.json").read_text(encoding="utf-8"))
    print("\n\n".join([main_table(runs), extra_table(runs), behaviour_table(runs),
                       retrieval_table(retrieval)]))
