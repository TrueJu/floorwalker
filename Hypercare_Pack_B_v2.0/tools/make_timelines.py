"""Set the timelines of the known issues in the fact table by rule (RAGEval: rules for structured fields).

Usage:
  python make_timelines.py facts_b.csv --seed 42 [--snapshot 3 09:30] [--solved-share 0.33] [--out facts_b.csv]

For every row of type known_issue it fills the empty columns since, status and solved_at:
  - since: Tag 1 (50 %), Tag 2 (30 %) or Tag 3 (20 %), between 07:00 and 17:55 in 5-minute steps,
    never after the snapshot (Tag 3, 09:30)
  - status: about a third of all known issues "gelöst", the rest "offen"
  - solved_at: 1 to 30 hours after since, during working hours (07:00–18:55), never after the
    snapshot (only for solved issues)
Values the team has already filled in are kept. The column art (Störung | Einzelproblem) is set by the
team, not by this script; empty art values are reported.
The same seed always gives the same result. Without --out the fact table is overwritten.
"""
import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pack_utils import OPTIONAL_FACT_COLUMNS, WEEKDAY, is_known_issue, load_facts, tag_time  # noqa: E402

DAY_WEIGHTS = {1: 0.5, 2: 0.3, 3: 0.2}


def fmt(day, minutes):
    return f"Tag {day} ({WEEKDAY.get(day, '??')}), {minutes // 60:02d}:{minutes % 60:02d}"


def absolute(day, minutes):
    return (day - 1) * 1440 + minutes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("facts")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--snapshot", nargs=2, default=["3", "09:30"])
    ap.add_argument("--solved-share", type=float, default=1 / 3)
    ap.add_argument("--out")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    snap_day = int(a.snapshot[0])
    h, m = a.snapshot[1].split(":")
    snap_abs = absolute(snap_day, int(h) * 60 + int(m))

    rows = load_facts(a.facts)
    issues = [r for r in rows if is_known_issue(r)]
    if not issues:
        raise SystemExit("no rows of type known_issue found")

    for r in issues:
        if not r["since"].strip():
            while True:
                day = rng.choices(list(DAY_WEIGHTS), weights=list(DAY_WEIGHTS.values()))[0]
                minutes = rng.randrange(7 * 60, 18 * 60, 5)
                if absolute(day, minutes) < snap_abs:
                    break
            r["since"] = fmt(day, minutes)

    already = sum(1 for r in issues if r["status"].strip() == "gelöst")
    target = round(len(issues) * a.solved_share) - already
    open_rows = [r for r in issues if not r["status"].strip()]
    feasible = []
    for r in open_rows:
        t = tag_time(r["since"])
        start = absolute(t[0], t[1] if t[1] is not None else 7 * 60)
        # solved 1 to 30 hours later, during working hours (07:00–18:55), before the snapshot
        slots = [x for x in range(start + 60, min(start + 30 * 60, snap_abs - 5) + 1, 5) if 7 * 60 <= x % 1440 <= 18 * 60 + 55]
        if slots:
            feasible.append((r, slots))
    rng.shuffle(feasible)
    solved = feasible[:max(0, target)]
    for r, slots in solved:
        end = rng.choice(slots)
        day, minutes = end // 1440 + 1, end % 1440
        r["status"], r["solved_at"] = "gelöst", fmt(day, minutes)
    for r in open_rows:
        if not r["status"].strip():
            r["status"] = "offen"

    cols = list(rows[0].keys())
    for c in OPTIONAL_FACT_COLUMNS:
        if c not in cols:
            cols.append(c)
    out = a.out or a.facts
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    n_solved = sum(1 for r in issues if r["status"] == "gelöst")
    print(f"seed {a.seed}: {len(issues)} known issues, {n_solved} gelöst, {len(issues) - n_solved} offen → {out}")
    for r in issues:
        print(f"  {r['fact_id']}: since {r['since']} | {r['status']}" + (f" | solved {r['solved_at']}" if r["solved_at"] else ""))
    no_art = [r["fact_id"] for r in issues if r["art"].strip() not in {"Störung", "Einzelproblem"}]
    if no_art:
        print("warning: art (Störung | Einzelproblem) missing for:", ", ".join(no_art))


if __name__ == "__main__":
    main()
