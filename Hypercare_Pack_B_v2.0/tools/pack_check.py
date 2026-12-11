"""Format check for the Hypercare Pack (Section 5.2): one entry = one node.

Usage:
  python pack_check.py <pack_dir> [--json index.json]
         [--require-art] [--snapshot 3 09:30] [--max-chars 30000]
         [--base <pack_dir_before>] [--key imperfection_key.md]

Checks (errors, exit code 1):
  - unique IDs; IDs with two capital letters, a hyphen and exactly two digits (optional -INT)
  - every line starting with "## " is a valid entry heading (no silently merged entries)
  - ID prefix matches its file (WG→01, AN→02, KP→03, KO→04, PL→05)
  - valid visibility; "Aktualisiert" present and in the form "Tag N (Mo), HH:MM"
  - known issues: status offen|gelöst, "Seit", "Gelöst" when solved, a workaround when open and user-facing
  - --require-art: known issues carry "Art: Störung | Einzelproblem"
  - --snapshot DAY HH:MM: no Aktualisiert/Seit/Gelöst after the snapshot
  - --max-chars N: the five files together stay under N characters
  - every cross-reference (e.g. AN-07) exists
  - --base DIR --key FILE: compared with the base pack, only the entries named in the
    imperfection key were added or changed, and nothing was removed
Warnings (no exit code): "ß", calendar dates, empty bodies.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pack_utils import PREFIX_SECTION, after_snapshot, parse_key  # noqa: E402

SECTIONS = {"01": "Was hat sich geändert", "02": "Anleitungen", "03": "Bekannte Probleme", "04": "Kontakte", "05": "Programmliste"}
VIS = {"nutzerseitig", "intern", "vertraulich"}
ART = {"Störung", "Einzelproblem"}
HEAD = re.compile(r"^## ([A-Z]{2}-\d{2}(?:-INT)?) · (.+)$")
META = re.compile(r"\*\*([^*:]+):\*\* ([^·]+?)(?= ·|$)")
REF = re.compile(r"\b(?:WG|AN|KP|KO|PL)-\d{2}(?:-INT)?\b")
AKT = re.compile(r"^Tag -?\d+ \((Mo|Di|Mi|Do|Fr|Sa|So)\), \d{2}:\d{2}$")
CAL_DATE = re.compile(r"\b\d{1,2}\.\s?\d{1,2}\.\s?(?:\d{4}|\d{2})\b|\b(?:19|20)\d{2}\b")


def parse(pack_dir, issues=None):
    """Parse the five pack files into entries. Malformed '## ' headings are reported into `issues` if given."""
    entries = []
    for f in sorted(Path(pack_dir).glob("0*_*.md")):
        if f.name[:2] not in SECTIONS:
            continue
        section = SECTIONS[f.name[:2]]
        cur = None
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            m = HEAD.match(line)
            if m:
                cur = {"id": m.group(1), "title": m.group(2), "section": section, "file": f.name, "meta": {}, "body": []}
                entries.append(cur)
                continue
            if line.startswith("## ") and issues is not None:
                issues.append(f"{f.name}:{n}: heading does not match '## <ID> · <Titel>' with a two-digit ID: «{line[:60]}»")
            if cur is not None:
                if line.startswith("**") and not cur["meta"]:
                    cur["meta"] = {k.strip(): v.strip() for k, v in META.findall(line)}
                else:
                    cur["body"].append(line)
    for e in entries:
        e["body"] = "\n".join(e["body"]).strip()
    return entries


def check(entries, require_art=False, snapshot=None):
    errors, warnings, ids = [], [], [e["id"] for e in entries]
    for i in sorted({x for x in ids if ids.count(x) > 1}):
        errors.append(f"duplicate id {i}")
    for e in entries:
        m, eid = e["meta"], e["id"]
        if PREFIX_SECTION.get(eid[:2]) != e["file"][:2]:
            errors.append(f"{eid}: ID prefix does not match file {e['file']}")
        if m.get("Sichtbarkeit") not in VIS:
            errors.append(f"{eid}: visibility missing or invalid")
        if "Aktualisiert" not in m:
            errors.append(f"{eid}: 'Aktualisiert' missing")
        elif not AKT.match(m["Aktualisiert"]):
            errors.append(f"{eid}: 'Aktualisiert' not in the form 'Tag N (Mo), HH:MM': «{m['Aktualisiert']}»")
        if e["section"] == "Bekannte Probleme":
            if m.get("Status") not in {"offen", "gelöst"}:
                errors.append(f"{eid}: status must be offen or gelöst")
            if "Seit" not in m:
                errors.append(f"{eid}: 'Seit' missing")
            if m.get("Status") == "gelöst" and "Gelöst" not in m:
                errors.append(f"{eid}: solved issue without 'Gelöst' time")
            if m.get("Status") == "offen" and m.get("Sichtbarkeit") == "nutzerseitig" and "Workaround" not in e["body"]:
                errors.append(f"{eid}: open issue without workaround")
            if require_art and m.get("Art") not in ART:
                errors.append(f"{eid}: 'Art' must be Störung or Einzelproblem")
        if snapshot:
            for field in ("Aktualisiert", "Seit", "Gelöst"):
                if field in m and after_snapshot(m[field], *snapshot):
                    errors.append(f"{eid}: '{field}' after the snapshot: «{m[field]}»")
        for r in sorted(set(REF.findall(e["body"]))):
            if r not in ids:
                errors.append(f"{eid}: reference {r} does not exist")
        text = e["title"] + "\n" + e["body"] + "\n" + " ".join(m.values())
        if "ß" in text:
            warnings.append(f"{eid}: contains 'ß' (Swiss spelling: 'ss')")
        if CAL_DATE.search(text):
            warnings.append(f"{eid}: looks like a calendar date or year: «{CAL_DATE.search(text).group(0)}»")
        if not e["body"]:
            warnings.append(f"{eid}: empty body")
    return errors, warnings


def compare(base_entries, entries, key):
    """Only entries named in the imperfection key may be added or changed; nothing may be removed."""
    errors = []
    allowed = {x for pair in key["outdated"] for x in pair} | set(key["near_duplicate"])
    base = {e["id"]: e for e in base_entries}
    new = {e["id"]: e for e in entries}
    for eid in sorted(set(base) - set(new)):
        errors.append(f"{eid}: removed compared with the base pack")
    for eid in sorted(set(new) - set(base)):
        if eid not in allowed:
            errors.append(f"{eid}: added but not in the imperfection key")
    for eid in sorted(set(new) & set(base)):
        a, b = base[eid], new[eid]
        if (a["title"], a["body"], a["meta"]) != (b["title"], b["body"], b["meta"]) and eid not in allowed:
            errors.append(f"{eid}: changed but not in the imperfection key")
    n_out, n_near = len(key["outdated"]), len(key["near_duplicate"])
    if n_out != 3:
        errors.append(f"imperfection key: {n_out} outdated pairs (expected 3)")
    if n_near != 2:
        errors.append(f"imperfection key: {n_near} IDs in the near-duplicate pair (expected 2)")
    for old, newer in key["outdated"]:
        for x in (old, newer):
            if x not in new:
                errors.append(f"imperfection key: {x} not in the pack")
    return errors


def arg(flag, n=1):
    if flag not in sys.argv:
        return None
    i = sys.argv.index(flag)
    vals = sys.argv[i + 1:i + 1 + n]
    return vals if n > 1 else vals[0]


if __name__ == "__main__":
    pack_dir = sys.argv[1]
    heading_issues = []
    entries = parse(pack_dir, heading_issues)
    snap = arg("--snapshot", 2)
    snapshot = None
    if snap:
        h, mi = snap[1].replace(".", ":").split(":")
        snapshot = (int(snap[0]), int(h) * 60 + int(mi))
    errors, warnings = check(entries, require_art="--require-art" in sys.argv, snapshot=snapshot)
    errors = heading_issues + errors
    files_chars = sum(len(f.read_text(encoding="utf-8")) for f in Path(pack_dir).glob("0*_*.md"))
    max_chars = arg("--max-chars")
    if max_chars and files_chars >= int(max_chars):
        errors.append(f"pack has {files_chars} characters (limit {max_chars})")
    if arg("--base"):
        if not arg("--key"):
            raise SystemExit("--base needs --key imperfection_key.md")
        errors += compare(parse(arg("--base")), entries, parse_key(arg("--key")))
    by_sec, vis = {}, {}
    for e in entries:
        by_sec[e["section"]] = by_sec.get(e["section"], 0) + 1
        v = e["meta"].get("Sichtbarkeit")
        vis[v] = vis.get(v, 0) + 1
    chars = sum(len(e["title"]) + len(e["body"]) for e in entries)
    print(f"entries: {len(entries)} | per section: {by_sec} | visibility: {vis}")
    print(f"characters: {chars} (title+body), {files_chars} (five files)")
    print("errors:", "none" if not errors else "")
    for x in errors:
        print("  -", x)
    if warnings:
        print("warnings:")
        for x in warnings:
            print("  -", x)
    if arg("--json"):
        Path(arg("--json")).write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if errors else 0)
