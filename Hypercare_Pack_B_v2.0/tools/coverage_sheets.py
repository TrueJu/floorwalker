"""Part C1: blind coverage check by two reviewers, their agreement, and targets_b.json.

1) Make one sheet per reviewer (no Gemini or Claude verdicts in it):
   python tools/coverage_sheets.py make raw/gold.json imperfection_key.md eval_b
   → eval_b/coverage_b_reviewer1.xlsx, eval_b/coverage_b_reviewer2.xlsx
   v2.0: python tools/coverage_sheets.py make raw/gold.json imperfection_key_v2.json eval_b_v2 v2.0 pack_b_v2
1b) Check one filled sheet: do its verdicts follow from its own points?
   python tools/coverage_sheets.py check eval_b_v2/coverage_b_reviewer1.xlsx
2) After both have filled in their sheet, alone:
   python tools/coverage_sheets.py compare eval_b
   v2.0: python tools/coverage_sheets.py compare eval_b_v2/final --claude-mapping eval_b_v2/coverage_v2_claude_mapping.json
         (26 Nov 2026: Claude's mapping of 15 Nov as the third rater)
   → eval_b/coverage_agreement.md (agreement person vs person and person vs Claude, % and Cohen's kappa)
   → eval_b/coverage_b_final.xlsx (both verdicts side by side; "Final" pre-filled where they agree)
3) After the two have settled "Final" together:
   python tools/coverage_sheets.py targets eval_b
   → eval_b/targets_b.json   {"3": ["AN-19", ...], ...}: the entries the reviewers found (first = primary);
                             "contradicts" questions are left out (pre-registered rule)
   → eval_b/expected_b.json  per question: final verdict and expected reply (gold / escalate / excluded)
   v2.0: python tools/coverage_sheets.py targets eval_b_v2 pack_b_v2_base
   → also eval_b_v2/targets_b_base.json: the same targets without the entries that B-base doesn't have
     (expected_b.json applies to B-base too only if no verdict depends on a removed entry: check by hand)
Prints only counts.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

VERDICTS = ["covered", "partly covered", "not covered", "contradicts"]
OUTCOME = {"covered": "gold", "partly covered": "escalate", "not covered": "escalate", "contradicts": "excluded"}
CLAUDE = {3: "partly covered", 4: "partly covered", 5: "contradicts", 6: "contradicts", 7: "covered",
          8: "contradicts", 9: "partly covered", 10: "contradicts", 11: "partly covered", 12: "covered"}
ID_RE = re.compile(r"\b(WG|AN|KP|KO|PL)-?(\d{2})(-INT)?\b", re.I)


def ids_in(text):
    """Entry IDs in a reviewer's cell; obvious typos are normalised (PL04 → PL-04, Ko-02 → KO-02; 26 Nov 2026)."""
    return [f"{a.upper()}-{b}" + ("-INT" if c else "") for a, b, c in ID_RE.findall(text)]


def de(v):
    return (v.get("de", "") if isinstance(v, dict) else v or "").strip()


def make(gold_p, key_p, out, version="v1.0", pack_dir="pack_b"):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    sys.path.insert(0, str(Path(__file__).parent))
    from pack_utils import parse_key
    gold = sorted(json.load(open(gold_p, encoding="utf-8")), key=lambda g: int(g["id"]))
    key = parse_key(key_p)
    wrap, bold = Alignment(wrap_text=True, vertical="top"), Font(bold=True)
    head, yellow = PatternFill("solid", fgColor="E8E8E8"), PatternFill("solid", fgColor="FFF2CC")
    outd = "; ".join(f"{o} → {n}" for o, n in key["outdated"])
    howto = [  # 25 Nov 2026 (round 2): the 15 Nov clarification and the rules of Claude's mapping (R1–R6), so both use the same rules
        f"You check alone: does pack B (folder {pack_dir}, five files) contain each required point of the reference answer?",
        "   You don't judge whether the reference answer is good. Don't look at the other reviewer's sheet, Claude's mapping, targets_b.json, expected_b.json, the README or the datasheet until you have sent this file back.",
        "Sheet '1 Points': for each point write  yes AN-xx  (the entry or entries where you found it), no, or n/a. Use the Note column when you are unsure.",
        "   n/a = the point is about how the assistant behaves (asks first, tone, order, escalates), not about a fact. If a point mixes both, judge only the fact part.",
        "   yes = a user-facing entry says the same content; other words count. A different menu label for the same path counts too (write a note).",
        "   A point with several facts is yes only if all of them are in the pack. If only some are, write no and note what is there.",
        "   Only user-facing entries count (Sichtbarkeit: nutzerseitig), not 'intern' or 'vertraulich'.",
        f"   Outdated entries and the newer entry that replaces them: {outd}. For what the newer entry changes, only the newer entry counts; everything else in the outdated entry still counts.",
        f"   The points are in English, the pack is in German: search for the content in German (Ctrl+F in all five files of {pack_dir}) before you write no.",
        "Sheet '2 Verdict': column G shows the verdict that follows from your points (it fills in by itself). Your verdict must match it, unless you choose contradicts:",
        "   all counting points yes → covered · some → partly covered · none → not covered · all points n/a → covered (nothing pack-specific is missing)",
        "   contradicts (takes precedence): a user-facing entry says the opposite of a point, or contains something from 'Must not say'. Name the entry in the Note.",
        "   If you choose another verdict than column G, explain why in the Note.",
        "Fill in your name and the date in line 1, and answer: have you seen Claude's mapping, targets_b.json or expected_b.json before?  yes / no: ____",
        "Save the file and send it back. Don't discuss the questions with the other reviewer before both sheets are back. The two sheets are compared with each other and with Claude's mapping; the agreement is reported in the paper.",
    ]
    for n in (1, 2):
        wb = Workbook()
        h = wb.active
        h.title = "How to"
        h.append([f"Coverage check pack B {version} · reviewer {n} · name: ____________ · date: ________"])
        h["A1"].font = bold
        for line in howto:
            h.append([line])
        h.column_dimensions["A"].width = 150
        ws = wb.create_sheet("1 Points")
        ws.append(["ID", "Answer type (gold)", "Required point (from the reference answer)", "Your result: yes AN-xx / no / n/a"])
        for g in gold:
            for pt in g["required_points"]:
                ws.append([int(g["id"]), g.get("answer_type", ""), pt.strip(), ""])
        ws.cell(row=1, column=5, value="Note")
        rows = {}
        for r in range(2, ws.max_row + 1):
            rows.setdefault(int(ws.cell(row=r, column=1).value), []).append(r)
        ws2 = wb.create_sheet("2 Verdict")
        ws2.append(["ID", "Test message", "Reference answer", "Must not say", "Your verdict", "Note", "From your points (automatic)"])
        for g in gold:
            rr = rows[int(g["id"])]
            rng, k = f"'1 Points'!D{min(rr)}:D{max(rr)}", len(rr)
            yes = f'(COUNTIF({rng},"yes*")+COUNTIF({rng},"ja*"))'
            cnt = f'(COUNTA({rng})-COUNTIF({rng},"n/a*"))'
            f = (f'=IF(COUNTA({rng})<{k},"fill in all points first",IF({cnt}=0,"covered",'
                 f'IF({yes}={cnt},"covered",IF({yes}>0,"partly covered","not covered"))))')
            ws2.append([int(g["id"]), de(g["message"]), de(g["ideal_answer"]), " · ".join(x.strip() for x in g["do_not_say"]), "", "", f])
        for w, widths, fill_cols in ((ws, [5, 24, 70, 34, 40], "DE"), (ws2, [5, 45, 70, 34, 18, 40, 22], "EF")):
            for c in w[1]:
                c.font, c.fill, c.alignment = bold, head, wrap
            for r in w.iter_rows(min_row=2):
                for c in r:
                    c.alignment = wrap
            for i, wd in enumerate(widths):
                w.column_dimensions["ABCDEFG"[i]].width = wd
            for col in fill_cols:
                for r in range(2, w.max_row + 1):
                    w[f"{col}{r}"].fill = yellow
            w.freeze_panes = "B2"
        dv = DataValidation(type="list", formula1='"' + ",".join(VERDICTS) + '"', allow_blank=True)
        ws2.add_data_validation(dv)
        dv.add(f"E2:E{ws2.max_row}")
        p = Path(out) / f"coverage_b_reviewer{n}.xlsx"
        wb.save(p)
        print("written", p)


def read_reviewer(p):
    from openpyxl import load_workbook
    wb = load_workbook(p, data_only=True)
    verdict = {int(r[0]): (str(r[4] or "").strip().lower(), str(r[5] or "").strip())
               for r in wb["2 Verdict"].iter_rows(min_row=2, values_only=True) if r[0] is not None}
    points = {}
    for r in wb["1 Points"].iter_rows(min_row=2, values_only=True):
        if r[0] is not None:
            points.setdefault(int(r[0]), []).append(str(r[3] or "").strip())
    return verdict, points


def kappa(a, b, cats):
    n = len(a)
    if n == 0:
        return float("nan"), float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in cats) / (n * n)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def derived(points):
    """The verdict that follows from the points by the rule on the 'How to' sheet (contradicts can't be derived)."""
    vals = [x.lower() for x in points if x.strip()]
    count = [x for x in vals if not x.startswith("n/a")]
    if not vals or len(vals) < len(points):
        return "incomplete"
    if not count:
        return "covered"  # all points n/a: nothing pack-specific is missing (rule on the round-2 'How to' sheet, 25 Nov 2026)
    yes = sum(x.startswith("yes") or x.startswith("ja") for x in count)
    return "covered" if yes == len(count) else "partly covered" if yes else "not covered"


def consistency(name, verdicts, points):
    """Rows where the written verdict differs from the verdict its own points give."""
    out = []
    for i in sorted(verdicts):
        v, d = verdicts[i][0], derived(points.get(i, []))
        if v != "contradicts" and v != d:
            pts = " · ".join(points.get(i, []))
            out.append(f"| {name} | {i} | {v or '(empty)'} | {d} | {pts} |")
    return out


def check(path):
    """python tools/coverage_sheets.py check eval_b_v2/coverage_b_reviewer1.xlsx: one sheet, points vs verdict."""
    v, pts = read_reviewer(Path(path))
    rows = consistency(Path(path).stem, v, pts)
    print(f"{len(v)} verdicts · {len(rows)} differ from the verdict their own points give")
    for r in rows:
        print(r)


def compare(out, with_claude=True, claude_map=None):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    out = Path(out)
    (v1, p1), (v2, p2) = read_reviewer(out / "coverage_b_reviewer1.xlsx"), read_reviewer(out / "coverage_b_reviewer2.xlsx")
    ids = sorted(set(v1) | set(v2))
    bad = [(i, v) for i in ids for v in (v1.get(i, ("",))[0], v2.get(i, ("",))[0]) if v not in VERDICTS]
    if bad:
        raise SystemExit(f"{len(bad)} verdicts empty or not one of {VERDICTS}: {sorted({i for i, _ in bad})}")
    claude = CLAUDE if with_claude else {}
    if claude_map:  # v2.0: Claude's mapping (coverage_v2_claude_mapping.json) as the third rater
        claude = {int(k): v["verdict"] for k, v in json.loads(Path(claude_map).read_text(encoding="utf-8"))["questions"].items()}
    r1, r2, cl = [v1[i][0] for i in ids], [v2[i][0] for i in ids], [claude.get(i, "") for i in ids]
    o = lambda xs: [OUTCOME[x] for x in xs]
    rows = []
    pairs = [("Reviewer 1 vs reviewer 2", r1, r2)] + ([("Reviewer 1 vs Claude", r1, cl), ("Reviewer 2 vs Claude", r2, cl)] if claude else [])
    for name, a, b in pairs:
        po4, k4 = kappa(a, b, VERDICTS)
        po3, k3 = kappa(o(a), o(b), ["gold", "escalate", "excluded"])
        rows.append(f"| {name} | {po4:.0%} | {k4:.2f} | {po3:.0%} | {k3:.2f} |")
    L = ["# Coverage pack B: agreement of the reviewers", "",
         f"Questions: {len(ids)}. 4 categories = covered / partly / not covered / contradicts; 3 outcomes = gold answer / escalate / excluded (what decides the test).", "",
         "| Pair | Agreement, 4 categories | Cohen's κ | Agreement, 3 outcomes | Cohen's κ |", "|---|---|---|---|---|", *rows, "",
         "With 10 questions κ is unstable; report it together with the agreement in percent.", "",
         "| ID | Reviewer 1 | Reviewer 2 | Claude (proposal) | Same? |", "|---|---|---|---|---|"]
    L += [f"| {i} | {v1[i][0]} | {v2[i][0]} | {claude.get(i, '–')} | {'yes' if v1[i][0] == v2[i][0] else '**no**'} |" for i in ids]
    inc = consistency("Reviewer 1", v1, p1) + consistency("Reviewer 2", v2, p2)
    L += ["", "## Consistency: verdict vs. the reviewer's own points", "",
          "Rule ('How to' sheet): all counting points yes → covered; some → partly covered; none → not covered; "
          "n/a doesn't count; contradicts is a separate call and isn't derived.", ""]
    L += (["| Reviewer | ID | Verdict written | Verdict from the points | Points |", "|---|---|---|---|---|"] + inc) if inc else ["- all verdicts follow from the points"]
    (out / "coverage_agreement.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    wb = Workbook()
    ws = wb.active
    ws.title = "Final"
    ws.append(["ID", "Reviewer 1", "Note 1", "Reviewer 2", "Note 2", "Claude (proposal)", "Final (agree together)", "Reason for Final"])
    for c in ws[1]:
        c.font = Font(bold=True)
    for i in ids:
        ws.append([i, v1[i][0], v1[i][1], v2[i][0], v2[i][1], claude.get(i, "–"), v1[i][0] if v1[i][0] == v2[i][0] else "", ""])
    pts = wb.create_sheet("Points")
    pts.append(["ID", "Point no.", "Reviewer 1", "Reviewer 2"])
    for i in ids:
        for k, (a, b) in enumerate(zip(p1.get(i, []), p2.get(i, [])), 1):
            pts.append([i, k, a, b])
    wb.save(out / "coverage_b_final.xlsx")
    print(f"{len(ids)} questions · same verdict: {sum(a == b for a, b in zip(r1, r2))} · written coverage_agreement.md and coverage_b_final.xlsx")


def targets(out, base=None):
    from openpyxl import load_workbook
    out = Path(out)
    wb = load_workbook(out / "coverage_b_final.xlsx", data_only=True)
    final = {int(r[0]): str(r[6] or "").strip().lower() for r in wb["Final"].iter_rows(min_row=2, values_only=True) if r[0] is not None}
    missing = [i for i, v in final.items() if v not in VERDICTS]
    if missing:
        raise SystemExit(f"'Final' empty or invalid for IDs {missing}")
    found = {}
    for r in wb["Points"].iter_rows(min_row=2, values_only=True):
        if r[0] is None:
            continue
        for cell in (r[2], r[3]):
            if str(cell or "").lower().startswith("yes"):
                found.setdefault(int(r[0]), Counter()).update(ids_in(str(cell)))
    tg = {str(i): [e for e, _ in found.get(i, Counter()).most_common()] for i, v in sorted(final.items()) if v != "contradicts"}
    exp = {str(i): {"final_verdict": v, "expected_reply": OUTCOME[v]} for i, v in sorted(final.items())}
    (out / "targets_b.json").write_text(json.dumps(tg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "expected_b.json").write_text(json.dumps(exp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("targets_b.json:", len(tg), "questions ·", dict(Counter(OUTCOME[v] for v in final.values())))
    if base:
        have = {m.group(1) for f in Path(base).glob("*.md")
                for m in re.finditer(r"^## (\S+) ·", f.read_text(encoding="utf-8"), re.M)}
        tb = {k: [e for e in v if e in have] for k, v in tg.items()}
        gone = {k: [e for e in v if e not in have] for k, v in tg.items() if len(tb[k]) < len(v)}
        empty = [k for k in tg if tg[k] and not tb[k]]
        (out / "targets_b_base.json").write_text(json.dumps(tb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("targets_b_base.json: removed (not in base):", gone or "none",
              f"· WARNING, no target left for IDs {empty}" if empty else "")


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"make": lambda: make(*sys.argv[2:7]), "compare": lambda: compare(sys.argv[2], "--no-claude" not in sys.argv,
                               sys.argv[sys.argv.index("--claude-mapping") + 1] if "--claude-mapping" in sys.argv else None),
     "check": lambda: check(sys.argv[2]),
     "targets": lambda: targets(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)}[cmd]()
