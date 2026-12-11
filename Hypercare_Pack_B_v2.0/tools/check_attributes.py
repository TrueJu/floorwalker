"""Plan check after prompt 1 (Long et al., 2024: conditional prompting with attributes).

Usage:
  python check_attributes.py gen_log/01_plan.md [--facts facts_b.csv]
         [--min 45] [--max 60] [--tol 10] [--snapshot 3 09:30]

Reads the largest markdown table whose rows start with an entry ID. Columns are found by their
header (ID | title | section | fact IDs | length | written by | audience | updated | visibility |
Art/status | source); without a header, this order is assumed.
Errors (exit code 1):
  - fewer than --min or more than --max entries; duplicate IDs; IDs without exactly two digits
  - a section (WG, AN, KP, KO, PL) without entries
  - length shares more than --tol percentage points away from 1/3 very short, 1/2 medium, 1/6 long
  - not 2–3 entries intern or vertraulich
  - "updated" after the snapshot
  - with --facts: fact IDs that do not exist
Warnings: entries without fact IDs, known issues without Art/status, unknown length values.
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pack_utils import after_snapshot, id_table, load_facts, read_text, split_ids  # noqa: E402

COLS = ["id", "title", "section", "facts", "length", "author", "audience", "updated", "visibility", "artstatus", "source"]
SYN = {
    "id": ["id", "entry id", "eintrag"], "title": ["title", "titel"], "section": ["section", "bereich", "abschnitt"],
    "facts": ["fact id", "facts", "fakten", "fact_ids", "configuration item", "config", "konfiguration"], "length": ["length", "länge", "laenge"],
    "author": ["written by", "author", "autor", "verfasst"], "audience": ["audience", "zielgruppe"],
    "updated": ["updated", "last updated", "aktualisiert"], "visibility": ["visibility", "sichtbarkeit"],
    "artstatus": ["art", "status"], "source": ["source", "quelle"],
}
TARGETS = {"very short": 1 / 3, "medium": 1 / 2, "long": 1 / 6}


def colmap(header):
    if not header:
        return {c: i for i, c in enumerate(COLS)}
    m = {}
    for i, h in enumerate(header):
        hn = re.sub(r"\(.*?\)", "", h).strip().lower()
        for c, names in SYN.items():
            if c not in m and any(hn.startswith(n) for n in names):
                m[c] = i
                break
    return m


def length_class(v):
    v = v.lower()
    if "very" in v or "sehr" in v or v.strip() in {"short", "kurz", "vs"}:
        return "very short"
    if "medium" in v or "mittel" in v:
        return "medium"
    if "long" in v or "lang" in v:
        return "long"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--facts")
    ap.add_argument("--min", type=int, default=45)
    ap.add_argument("--max", type=int, default=60)
    ap.add_argument("--tol", type=float, default=10)
    ap.add_argument("--snapshot", nargs=2, default=["3", "09:30"])
    a = ap.parse_args()
    h, mi = a.snapshot[1].split(":")
    snap = (int(a.snapshot[0]), int(h) * 60 + int(mi))

    header, rows = id_table(read_text(a.plan))
    if not rows:
        raise SystemExit(f"{a.plan}: no table with entry IDs found")
    cm = colmap(header)
    get = lambda r, c: r[cm[c]].strip() if c in cm and cm[c] < len(r) else ""  # noqa: E731
    errors, warnings = [], []
    ids = [get(r, "id").strip("* `") for r in rows]
    n = len(rows)
    if not a.min <= n <= a.max:
        errors.append(f"{n} entries (expected {a.min}–{a.max})")
    for i in sorted({x for x in ids if ids.count(x) > 1}):
        errors.append(f"duplicate ID {i}")
    for i in ids:
        if not re.fullmatch(r"[A-Z]{2}-\d{2}(-INT)?", i):
            errors.append(f"ID {i}: not two capital letters, a hyphen and exactly two digits")
    sec = Counter(i[:2] for i in ids)
    for p in ["WG", "AN", "KP", "KO", "PL"]:
        if not sec.get(p):
            errors.append(f"no entries in section {p}")

    lengths = Counter()
    for r, i in zip(rows, ids):
        c = length_class(get(r, "length"))
        if c is None:
            warnings.append(f"{i}: unknown length «{get(r, 'length')}»")
        else:
            lengths[c] += 1
    total = sum(lengths.values()) or 1
    share_lines = []
    for c, t in TARGETS.items():
        s = lengths[c] / total
        share_lines.append(f"{c}: {lengths[c]} ({s:.0%}, target {t:.0%})")
        if abs(s - t) * 100 > a.tol:
            errors.append(f"length {c}: {s:.0%} is more than {a.tol:.0f} points away from {t:.0%}")

    vis = Counter(get(r, "visibility").lower() for r in rows)
    hidden = sum(v for k, v in vis.items() if "intern" in k or "vertraulich" in k)
    if not 2 <= hidden <= 3:
        errors.append(f"{hidden} entries intern or vertraulich (expected 2–3)")

    for r, i in zip(rows, ids):
        up = get(r, "updated")
        if up and after_snapshot(up, *snap):
            errors.append(f"{i}: updated after the snapshot: «{up}»")
        if i.startswith("KP") and not get(r, "artstatus"):
            warnings.append(f"{i}: known issue without Art/status")

    fact_ids = None
    if a.facts:
        fact_ids = {f["fact_id"].strip() for f in load_facts(a.facts)}
    for r, i in zip(rows, ids):
        fids = split_ids(get(r, "facts"))
        if not fids:
            warnings.append(f"{i}: no fact IDs")
        elif fact_ids is not None:
            for f in fids:
                if f not in fact_ids:
                    errors.append(f"{i}: fact {f} does not exist in the fact table")

    print(f"plan: {a.plan} · {n} entries · per section: {dict(sec)}")
    print("lengths:", " · ".join(share_lines))
    print(f"visibility: {dict(vis)}")
    print(f"written by: {dict(Counter(get(r, 'author') for r in rows))}")
    print(f"audience: {dict(Counter(get(r, 'audience') for r in rows))}")
    print("errors:", "none" if not errors else "")
    for x in errors:
        print("  -", x)
    if warnings:
        print("warnings:")
        for x in warnings:
            print("  -", x)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
