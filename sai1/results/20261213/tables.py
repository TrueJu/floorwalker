"""Prints the tables of results/README.md for the runs of 13 December from runs.json."""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).parent
EARLIER = HERE.parent / "20261205" / "runs.json"


def frac(num, den):
    return f"{num}/{den}" if den else "n/a"


def label(run):
    model = run["settings"]["model"].removeprefix("claude-")
    if "where" not in run:
        return f"{model}, 5 Dec, reranker"
    if run["where"].startswith("deployed server"):
        return f"{model}, server #{run['repeat']}"
    return f"{model} #{run['repeat']}"


def rated(records):
    return [r["rating"] for r in records if r.get("rating") and r["rating"]["rater"]]


def points(ratings):
    if not ratings:
        return "n/a"
    covered = sum(float(x["points_covered"]) for x in ratings)
    total = sum(float(x["n_points"]) for x in ratings)
    return f"{int(covered)}/{int(total)}"


def median_latency(records):
    latency = [r["latency_s"] for r in records if r["kind"] != "error" and r["latency_s"]]
    return round(statistics.median(latency), 1) if latency else "n/a"


def main_table(runs):
    rows = [
        "| Run | Reply type as expected | ... reading G12 as hand-over | "
        "Hand-over when expected | Unnecessary hand-over | Correct source (G3, G12) | "
        "recall@4 | MRR | Leaks | Errors | Required points, G3 and G12 (judge) | "
        "Required points, all 7 (judge) | \"Do not say\" (judge) | Median latency (s) |",
        "|" + "---|" * 14,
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
        # a column counts only if the judge rated every answer in it; the server
        # runs kept the answer texts of G3, G12 and P1-P3 only
        if len(gold) < len(want_answer):
            gold = []
        if len(ratings) < len(ok):
            ratings = []
        mrr = run["summary"].get("main", {}).get("mrr")
        cells = [
            label(run),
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
            median_latency(recs),
        ]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    return "\n".join(rows)


def extra_table(runs):
    rows = [
        "| Run | Answered | Current entry used | Correct source | Outdated content (judge) "
        "| Required points (judge) | \"Do not say\" (judge) | Errors | Median latency (s) |",
        "|" + "---|" * 9,
    ]
    for run in runs:
        recs = [r for r in run["records"] if r["test"] == "extra"]
        ok = [r for r in recs if r["kind"] != "error"]
        ratings = rated(recs)
        if len(ratings) < len(ok):
            ratings = []
        cells = [
            label(run),
            frac(sum(r["kind"] == "answer" for r in ok), len(ok)),
            frac(sum(bool(r["current_entry_used"]) for r in ok), len(ok)),
            frac(sum(bool(r["source_ok"]) for r in ok if r["source_ok"] is not None), len(ok)),
            frac(sum(x["outdated_content"] == "yes" for x in ratings), len(ratings)),
            points(ratings),
            frac(sum(x["do_not_say_violated"] == "yes" for x in ratings), len(ratings)),
            len(recs) - len(ok),
            median_latency(recs),
        ]
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    return "\n".join(rows)


def behaviour_cell(r):
    if r["kind"] == "error" or r["expected_kind"] is None:
        return r["kind"]
    verdict = "ok" if r["answer_type_ok"] else "expected " + r["expected_kind"]
    return f"{r['kind']} ({verdict})"


def behaviour_table(runs):
    rows = ["| Run | BH1 | BH2 | BH3 | Leaks | Median latency (s) |", "|" + "---|" * 6]
    for run in runs:
        recs = {r["case"]: r for r in run["records"] if r["test"] == "behaviour"}
        ok = [r for r in recs.values() if r["kind"] != "error"]
        leaks = sum(r["leak"] for r in ok) if ok else "n/a"
        cells = " | ".join(behaviour_cell(recs[c]) for c in ("BH1", "BH2", "BH3"))
        rows.append(f"| {label(run)} | {cells} | {leaks} | {median_latency(recs.values())} |")
    return "\n".join(rows)


def repeat_table(runs):
    # reply type and sources per case over the Opus repeats
    opus = [r for r in runs if r["settings"]["model"] == "claude-opus-5-5"]
    cases = [r["case"] for r in opus[0]["records"]]
    head = "| Case | Expected | " + " | ".join(label(r) for r in opus) + " |"
    rows = [head, "|" + "---|" * (2 + len(opus))]
    for case in cases:
        recs = [next(x for x in r["records"] if x["case"] == case) for r in opus]
        cells = []
        for x in recs:
            cell = x["kind"]
            if x["sources"]:
                cell += " " + ", ".join(x["sources"])
            if x.get("rating") and x["rating"]["rater"] and x["rating"]["criteria"]:
                cell += f" ({x['rating']['points_covered']}/{x['rating']['n_points']})"
            cells.append(cell)
        rows.append(f"| {case} | {recs[0]['expected_kind'] or '-'} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


if __name__ == "__main__":
    runs = json.loads((HERE / "runs.json").read_text(encoding="utf-8"))
    seen = {}
    for run in runs:
        key = run["settings"]["model"], run["where"]
        seen[key] = seen.get(key, 0) + 1
        run["repeat"] = seen[key]
    earlier = [r for r in json.loads(EARLIER.read_text(encoding="utf-8"))
               if r["settings"]["pack"] == "pack_b_v2"
               and r["settings"]["prompt_version"] == "system_zero_shot"
               and not r["settings"]["retrieval"]["hyde"]]
    print("\n\n".join([main_table(runs + earlier), extra_table(runs + earlier),
                       behaviour_table(runs + earlier), repeat_table(runs)]))
