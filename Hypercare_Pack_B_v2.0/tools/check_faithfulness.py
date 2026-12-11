"""Faithfulness check (Long et al., 2024: direct evaluation): the pack uses only values from the fact table.

Usage:
  python check_faithfulness.py --pack pack_b --facts facts_b.csv
         [--provenance provenance_b.md] [--key imperfection_key.md]
         [--allow "079 555 01 23"] [--out checks_faithfulness.md]

Part 1, values in the entry texts (title and body; the metadata line is checked by pack_check.py):
  - every 4-digit number (internal phone numbers) and every phone number must occur in a fact value
  - every clock time (e.g. 07:00) must occur in a fact value or in the since/solved_at columns
  - every term in «…» that is not in any fact value is listed for review by hand: it may be a general
    screen label («Installieren») or an invented organisation value
Part 2, with --provenance (the table "entry ID | fact IDs used | source" from prompt 2):
  - every fact ID exists in the fact table
  - every planned fact appears in its entry: numbers, times and «» terms of the fact verbatim;
    otherwise at least 40 % of the fact's content words
  - v2 (fact rows of type "config", one per configuration item, from check_config.py): the item counts
    as found if at least one of its fields is in the entry; values of its other fields only give warnings
Entries that are outdated in the imperfection key only get warnings.
Exit code 1 on errors (part 1 values not in the fact table, unknown fact IDs, missing planned values).
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pack_check import parse  # noqa: E402
from pack_utils import clock_times, entry_text, id_table, load_facts, norm, parse_key, read_text, split_ids  # noqa: E402

NUM4 = re.compile(r"(?<![\d'’])(?<![\d][.,:])\d{4}(?!\d)(?![.,:]\d)")
PHONE = re.compile(r"\b0\d{2}[ ]?\d{3}[ ]?\d{2}[ ]?\d{2}\b")
GUILLEMETS = re.compile(r"«([^»]{1,80})»")
STOP = set("""aber alle allen auch auf aus bei bis das dass dem den der des die dies diese durch ein eine einem einen einer
für gibt hat ihr ihre ist kann mit nach nicht noch nur oder sich sie sind und vom von vor wenn werden wird wie wir zum zur
über unter beim nach neu neue neuen""".split())


def content_words(text):
    return {w for w in re.findall(r"[a-zäöü0-9]{4,}", norm(text)) if w not in STOP}


def atoms(text):
    """Values that must appear verbatim: 4-digit numbers, phone numbers, clock times, «» terms."""
    t = text or ""
    return set(NUM4.findall(t)) | {re.sub(r"\s", "", p) for p in PHONE.findall(t)} | clock_times(t) | {norm(x) for x in GUILLEMETS.findall(t)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", required=True)
    ap.add_argument("--facts", required=True)
    ap.add_argument("--provenance")
    ap.add_argument("--key")
    ap.add_argument("--allow", action="append", default=["079 555 01 23"])
    ap.add_argument("--out")
    a = ap.parse_args()

    facts = load_facts(a.facts)
    by_id = {f["fact_id"].strip(): f for f in facts}
    fact_blob = norm(" ".join(" ".join([f["value"], f["since"], f["solved_at"]]) for f in facts))
    fact_nums = set(NUM4.findall(fact_blob)) | {re.sub(r"\s", "", p) for p in PHONE.findall(fact_blob)}
    fact_times = clock_times(fact_blob)
    allowed = {re.sub(r"\s", "", x) for x in a.allow} | set(a.allow)
    outdated = set()
    if a.key:
        outdated = {old for old, _ in parse_key(a.key)["outdated"]}

    entries = [e for e in parse(a.pack)]
    errors, warnings, review = [], [], {}
    checked = found = 0
    for e in entries:
        text = entry_text(e)
        target = warnings if e["id"] in outdated else errors
        for n in sorted(set(NUM4.findall(text)) | {re.sub(r"\s", "", p) for p in PHONE.findall(text)}):
            checked += 1
            if n in fact_nums or n in allowed:
                found += 1
            else:
                target.append(f"{e['id']}: number {n} is not in the fact table")
        for t in sorted(clock_times(text)):
            checked += 1
            if t in fact_times:
                found += 1
            else:
                target.append(f"{e['id']}: clock time {t} is not in the fact table")
        for g in GUILLEMETS.findall(text):
            if norm(g) not in fact_blob:
                review.setdefault(g, []).append(e["id"])

    planned = present = 0
    if a.provenance:
        _, rows = id_table(read_text(a.provenance))
        ents = {e["id"]: e for e in entries}
        if not rows:
            errors.append(f"{a.provenance}: no table with entry IDs found")
        for r in rows:
            eid = r[0].strip("* `")
            fids = split_ids(r[1]) if len(r) > 1 else []
            if eid not in ents:
                errors.append(f"provenance: entry {eid} is not in the pack")
                continue
            text = norm(entry_text(ents[eid]))
            words = content_words(text)
            for fid in fids:
                if fid not in by_id:
                    errors.append(f"{eid}: fact {fid} does not exist in the fact table")
                    continue
                planned += 1
                val = by_id[fid]["value"]
                if by_id[fid]["type"].strip() == "config":  # v2: an entry may use only some fields of an item
                    hits, miss = 0, []
                    meta = " ".join(f"{k} {v}" for k, v in ents[eid].get("meta", {}).items())
                    text = norm(entry_text(ents[eid]) + "\n" + meta)  # metadata fields (Aktualisiert …) count too
                    words = content_words(text)
                    for part in val.split(" · "):
                        fv = part.split(": ", 1)[-1]
                        m = atoms(fv)
                        if m:
                            gone = [x for x in m if x not in text and x not in re.sub(r"\s", "", text)]
                            hits += not gone
                            miss += gone
                        else:
                            cw = content_words(fv)
                            hits += (len(cw & words) / len(cw) if cw else 1.0) >= 0.4
                    if hits:
                        present += 1
                        if miss:
                            warnings.append(f"{eid}: item {fid} used in part; value(s) of other fields not in the entry: {', '.join(sorted(set(miss)))}")
                    else:
                        (warnings if eid in outdated else errors).append(f"{eid}: planned item {fid} – no field of it found in the entry")
                    continue
                must = atoms(val)
                if must:
                    missing = [x for x in must if x not in text and x not in re.sub(r"\s", "", text)]
                    if missing:
                        (warnings if eid in outdated else errors).append(f"{eid}: planned fact {fid} – value(s) missing: {', '.join(sorted(missing))}")
                    else:
                        present += 1
                else:
                    cw = content_words(val)
                    share = len(cw & words) / len(cw) if cw else 1.0
                    if share >= 0.4:
                        present += 1
                    else:
                        warnings.append(f"{eid}: planned fact {fid} may be missing (only {share:.0%} of its content words found)")

    L = ["# Faithfulness check", "",
         f"Pack: {a.pack} · {len(entries)} entries · fact table: {a.facts} ({len(facts)} facts)", "",
         f"**Part 1, values in the texts:** {found} of {checked} numbers and clock times are in the fact table"
         + (f" ({found / checked:.0%})" if checked else ""), ""]
    if a.provenance:
        L += [f"**Part 2, planned facts:** {present} of {planned} found in their entries"
              + (f" ({present / planned:.0%})" if planned else ""), ""]
    L += ["## Errors", ""] + ([f"- {x}" for x in errors] or ["- none"])
    L += ["", "## Warnings", ""] + ([f"- {x}" for x in warnings] or ["- none"])
    L += ["", "## «» terms not in the fact table (review by hand: general screen label or invented value?)", ""]
    L += [f"- «{g}»: {', '.join(sorted(set(ids)))}" for g, ids in sorted(review.items())] or ["- none"]
    out = "\n".join(L) + "\n"
    print(out)
    if a.out:
        Path(a.out).write_text(out, encoding="utf-8")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
