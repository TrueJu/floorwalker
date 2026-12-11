"""Step 13 helper: for each review finding, check whether its quoted old text exists, and in which entry.

Usage: python tools/verify_review.py REVIEW_TSV PACK_DIR
Reads the tab-separated review table (entry ID, problem, evidence, «old» → «new»). Prints per finding:
the cited entry, where the evidence and the old text really occur (exact, then ignoring case),
and whether old and new text are identical. Never changes the pack.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pack_check import parse  # noqa: E402

def find(entries, s):
    s = s.strip().lstrip("- ").strip()
    exact = [e["id"] for e in entries if s and s in e["body"] + "\n" + e["title"]]
    if exact:
        return exact, "exact"
    low = [e["id"] for e in entries if s and s.lower() in (e["body"] + e["title"]).lower()]
    return low, ("case-insensitive" if low else "not found")

entries = parse(sys.argv[2])
for n, line in enumerate(Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()[1:], 1):
    c = line.split("\t")
    if len(c) < 4:
        continue
    eid, problem, evidence, fix = c[0].strip(), c[1], c[2], c[3]
    m = re.match(r"\s*«(.*)»\s*→\s*«(.*)»\s*$", fix)
    old, new = (m.group(1), m.group(2)) if m else (fix, "")
    ev = evidence.strip().strip("«»").split("...")[0]
    ev_ids, ev_how = find(entries, ev)
    old_ids, old_how = find(entries, old)
    print(f"{n:>2} {eid:<10} evidence: {ev_how} in {ev_ids or '–'} | old text: {old_how} in {old_ids or '–'} | old == new: {old.strip() == new.strip()}")
