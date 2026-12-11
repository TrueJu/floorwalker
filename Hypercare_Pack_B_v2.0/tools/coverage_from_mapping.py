"""Pack B v2.0: write Claude's coverage mapping (replacing the two human reviewers, team decision 15 Nov 2026).

Usage:
  python tools/coverage_from_mapping.py eval_b_v2/coverage_v2_claude_mapping.json raw/gold.json eval_b_v2

Writes to eval_b_v2/:
  coverage_b_v2_claude.xlsx   the mapping in the reviewer-sheet layout (points with entry and note; verdicts with reason)
  coverage_b_final.xlsx       "Final" = Claude's verdict (input for: coverage_sheets.py targets eval_b_v2)
  coverage_mapping_v2.md      report: decision, rules, every point and verdict, totals
Never edits the mapping: points, notes and verdicts are copied as they are. Prints counts.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from coverage_sheets import OUTCOME, VERDICTS, derived  # noqa: E402

m_p, gold_p, out = sys.argv[1:4]
m = json.loads(Path(m_p).read_text(encoding="utf-8"))
gold = {int(g["id"]): g for g in json.load(open(gold_p, encoding="utf-8"))}
de = lambda v: (v.get("de", "") if isinstance(v, dict) else v or "").strip()  # noqa: E731
out = Path(out)
q = {int(k): v for k, v in m["questions"].items()}
assert set(q) == set(gold), "mapping and gold standard don't have the same IDs"
for i, v in q.items():
    assert v["verdict"] in VERDICTS and len(v["points"]) == len(gold[i]["required_points"]) == len(v["notes"]), i
    d = derived(v["points"])
    assert v["verdict"] == "contradicts" or v["verdict"] == d, f"ID {i}: verdict {v['verdict']} vs points {d}"

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font  # noqa: E402

wb = Workbook()
h = wb.active
h.title = "How to"
h.append(["Coverage mapping pack B v2.0 · " + m["rater"]])
h.append(["Not a human reviewer. Replaces the two blind human reviewers by team decision (15 Nov 2026); no agreement measure."])
for r in m["rules"]:
    h.append([r])
p = wb.create_sheet("1 Points")
p.append(["ID", "Answer type (gold)", "Required point (from the reference answer)", "Result: yes AN-xx / no / n/a", "Note"])
for i in sorted(q):
    for pt, res, note in zip(gold[i]["required_points"], q[i]["points"], q[i]["notes"]):
        p.append([i, gold[i].get("answer_type", ""), pt.strip(), res, note])
v = wb.create_sheet("2 Verdict")
v.append(["ID", "Test message", "Reference answer", "Must not say", "Verdict", "Reason"])
for i in sorted(q):
    v.append([i, de(gold[i]["message"]), de(gold[i]["ideal_answer"]), " · ".join(x.strip() for x in gold[i]["do_not_say"]),
              q[i]["verdict"], q[i]["reason"]])
for ws in (p, v):
    for c in ws[1]:
        c.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
wb.save(out / "coverage_b_v2_claude.xlsx")

f = Workbook()
ws = f.active
ws.title = "Final"
ws.append(["ID", "Reviewer 1", "Note 1", "Reviewer 2", "Note 2", "Claude (mapping)", "Final (agree together)", "Reason for Final"])
for i in sorted(q):
    ws.append([i, "–", "", "–", "", q[i]["verdict"], q[i]["verdict"], "Claude's mapping (team decision 15 Nov 2026): " + q[i]["reason"]])
pts = f.create_sheet("Points")
pts.append(["ID", "Point no.", "Claude", "–"])
for i in sorted(q):
    for k, res in enumerate(q[i]["points"], 1):
        pts.append([i, k, res, ""])
f.save(out / "coverage_b_final.xlsx")

tot = Counter(x["verdict"] for x in q.values())
L = ["# Coverage mapping pack B v2.0 (Claude)", "",
     '- **Status (26 Nov 2026):** third rater. The expected replies come from the final verdicts of the two human reviewers (`coverage_agreement.md`, `coverage_b_final.xlsx`; in the hand-over in `tests/coverage/`); their final verdicts match this mapping on all 10 questions.',
     f"- **Rater:** {m['rater']}.",
     f"- **Pack:** {m['pack']}.",
     "- **Why Claude:** team decision of 15 Nov 2026, after the first pass of reviewer 1 couldn't be used (all 10 verdicts contradicted the reviewer's own points; `returned/excluded/coverage_b_reviewer1_first_pass_2026-11-15.xlsx`, excluded: instructions misunderstood).",
     "- **Deviation from the pre-registration** (`prereg_pack_b_v2.md`, A5: blind check by two team members, agreement as Cohen's κ). There is no human check and no agreement measure; Claude isn't blind to the gold standard.", "",
     "## Rules (applied to every point)", ""] + [f"- {r}" for r in m["rules"]] + ["",
     "## Result", "",
     f"- covered {tot['covered']} · partly covered {tot['partly covered']} · not covered {tot['not covered']} · contradicts {tot['contradicts']}",
     "- expected reply on pack B: " + ", ".join(f"{k} {n}" for k, n in Counter(OUTCOME[x['verdict']] for x in q.values()).items()), "",
     "| ID | Point 1 | Point 2 | Point 3 | Verdict | Expected reply | Reason |", "|---|---|---|---|---|---|---|"]
for i in sorted(q):
    pp = q[i]["points"] + [""] * (3 - len(q[i]["points"]))
    L.append(f"| {i} | {pp[0]} | {pp[1]} | {pp[2]} | **{q[i]['verdict']}** | {OUTCOME[q[i]['verdict']]} | {q[i]['reason']} |")
L += ["", "## Every point with its note", ""]
for i in sorted(q):
    L += [f"### ID {i} · {gold[i].get('answer_type', '')}", ""]
    for k, (pt, res, note) in enumerate(zip(gold[i]["required_points"], q[i]["points"], q[i]["notes"]), 1):
        L.append(f"{k}. *{pt.strip()}* → **{res}**. {note}")
    L += ["", f"**Verdict: {q[i]['verdict']}.** {q[i]['reason']}", ""]
(out / "coverage_mapping_v2.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"{len(q)} questions · {dict(tot)} · written coverage_b_v2_claude.xlsx, coverage_b_final.xlsx, coverage_mapping_v2.md")
