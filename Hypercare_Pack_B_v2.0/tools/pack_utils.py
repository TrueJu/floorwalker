"""Shared helpers for the pack-B tools: text, IDs, markdown tables, fact table, imperfection key."""
import csv
import json
import re
from pathlib import Path

ID_RE = re.compile(r"\b(?:WG|AN|KP|KO|PL)-\d{2}(?:-INT)?\b")
PREFIX_SECTION = {"WG": "01", "AN": "02", "KP": "03", "KO": "04", "PL": "05"}
WEEKDAY = {1: "Mo", 2: "Di", 3: "Mi", 4: "Do", 5: "Fr", 6: "Sa", 7: "So"}
TAG_TIME_RE = re.compile(r"Tag\s*(-?\d+)(?:\s*\([A-Za-z]{2}\))?(?:,\s*(\d{1,2})[:.](\d{2}))?")
CLOCK_RE = re.compile(r"(?<!\d)(?<!\d[:.])([01]?\d|2[0-3])[:.]([0-5]\d)(?!\d)(?![:.]\d)")
KNOWN_ISSUE_TYPES = {"known_issue", "known issue", "known-issue", "bekanntes problem", "kp"}
OPTIONAL_FACT_COLUMNS = ["art", "since", "status", "solved_at"]


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def norm(text):
    """Lower case, Swiss spelling, unified dashes and spaces: for tolerant comparisons."""
    t = text.lower().replace("ß", "ss").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", t).strip()


def tag_time(text):
    """'Tag 2 (Di), 14:20' -> (2, 860) minutes since midnight, or (day, None) without a time; None if no day."""
    m = TAG_TIME_RE.search(text or "")
    if not m:
        return None
    day = int(m.group(1))
    minutes = int(m.group(2)) * 60 + int(m.group(3)) if m.group(2) else None
    return day, minutes


def after_snapshot(text, snap_day, snap_min):
    t = tag_time(text)
    if not t:
        return False
    day, minutes = t
    return day > snap_day or (day == snap_day and minutes is not None and minutes > snap_min)


def clock_times(text):
    return {f"{int(h):02d}:{m}" for h, m in CLOCK_RE.findall(text or "")}


def md_tables(text):
    """All markdown tables in a text, each as a list of rows (lists of cells); separator rows removed."""
    tables, cur = [], []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.count("|") >= 2:
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells and all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            cur.append(cells)
        elif cur:
            tables.append(cur)
            cur = []
    if cur:
        tables.append(cur)
    return tables


def id_table(text, min_rows=1):
    """The largest markdown table whose rows start with an entry ID; returns (header or None, rows)."""
    best = (None, [])
    for t in md_tables(text):
        rows = [r for r in t if r and ID_RE.fullmatch(r[0].strip("* `"))]
        header = t[0] if t and not ID_RE.fullmatch(t[0][0].strip("* `")) else None
        if len(rows) >= min_rows and len(rows) > len(best[1]):
            best = (header, rows)
    return best


def split_ids(cell, pattern=r"[A-Za-z]{1,3}-?\d{1,4}"):
    """'F012, F031' -> ['F012', 'F031']; dashes and empty markers return []."""
    if not cell or cell.strip() in {"-", "–", "—", "n/a", "keine", "none"}:
        return []
    return re.findall(pattern, cell)


def load_facts(path):
    """Fact table as a list of dicts (fact_id, type, value, source, optional art/since/status/solved_at)."""
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    missing = {"fact_id", "type", "value", "source"} - set(rows[0].keys() if rows else [])
    if missing:
        raise SystemExit(f"{path}: missing columns {sorted(missing)}")
    for r in rows:
        for c in OPTIONAL_FACT_COLUMNS:
            r.setdefault(c, "")
            r[c] = r[c] or ""
    return rows


def is_known_issue(row):
    return norm(row.get("type", "")) in KNOWN_ISSUE_TYPES


def parse_key(path):
    """imperfection_key.md (or .json) -> {'outdated': [(old, new), ...], 'near_duplicate': [id, id]}."""
    p = Path(path)
    if p.suffix.lower() == ".json":
        data = json.loads(read_text(p))
        return {"outdated": [tuple(x) for x in data.get("outdated", [])], "near_duplicate": list(data.get("near_duplicate", []))}
    outdated, near = [], []
    for line in read_text(p).splitlines():
        if not ID_RE.search(line):
            continue
        m = re.search(r"near|dupl", line, re.IGNORECASE)
        before, after = (line[:m.start()], line[m.start():]) if m else (line, "")
        if m and not ID_RE.search(after):  # label after the IDs, e.g. "| AN-08 | AN-15 | near-duplicate |"
            before, after = "", line
        ids_out = ID_RE.findall(before)
        outdated.extend((ids_out[i], ids_out[i + 1]) for i in range(0, len(ids_out) - 1, 2))
        near.extend(i for i in ID_RE.findall(after) if i not in near)
    return {"outdated": outdated, "near_duplicate": near}


def entry_text(e):
    """Title and body of a parsed pack entry, without the metadata line."""
    return f"{e['title']}\n{e['body']}"
