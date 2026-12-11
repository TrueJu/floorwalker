"""Pack B v2.0: check the configuration from prompt C by the pre-registered rule (no human judgement).

Usage:
  python tools/check_config.py CONFIG.csv FACTS.csv CHANGE_DESCRIPTION.md DENYLIST.txt OUT_DIR
  e.g. python tools/check_config.py gen_log_v2/00_configuration.csv input_b_v2/facts_b.csv \
         input_b_v2/change_description.md raw/denylist.txt gen_log_v2

CONFIG.csv is the content of the csv code block from the model reply, saved unchanged.
Rule (prereg_pack_b_v2.md, A3): a row is accepted unless one of these holds; then it is rejected
and listed with its reason. Rows are never edited.
  R1 format: not 5 fields; item_id not C + 3 digits; empty field or value; unknown section
  R2 source: not an existing fact ID, "change description", «allgemein» or «simuliert»
  R3 row citing a fact: a 4-digit number, phone number or clock time that the fact doesn't contain
  R4 known issue: in an item that cites a known-issue fact, an Art/status/since/solved value
     that differs from that fact
  R5 «allgemein»: contains a 4-digit number, phone number or clock time;
     change description: contains one that the change description doesn't contain
  R6 a day/time after the snapshot Tag 3 (Mi), 09:30
  R7 «simuliert» value with a phone number other than the fictional 079 555 01 23
  R8 denylist: contains an original term of the organisation
Writes to OUT_DIR:
  00_configuration_accepted.csv   accepted rows (same columns)
  00_configuration_check.md       counts, every rejected row with its reason, sha256 of both files
  00c_acceptance_message.txt      the message for the model chat (template + decision)
  config_as_facts.csv             accepted items as fact-table rows (one row per item) plus the facts,
                                  for check_attributes.py and check_faithfulness.py
Prints only counts (no row contents, because rows could hold denylist terms).
"""
import csv
import hashlib
import io
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_denylist import pattern  # noqa: E402
from pack_utils import after_snapshot, clock_times, norm  # noqa: E402

SECTIONS = {"was hat sich geändert": "WG", "was hat sich geaendert": "WG", "anleitungen": "AN",
            "bekannte probleme": "KP", "kontakte": "KO", "programmliste": "PL"}
for _f, _s in [("01_was_hat_sich_geaendert", "WG"), ("02_anleitungen", "AN"), ("03_bekannte_probleme", "KP"),
               ("04_kontakte", "KO"), ("05_programmliste", "PL")]:
    SECTIONS[_f] = SECTIONS[_f + ".md"] = SECTIONS[_s.lower()] = _s
NUM4 = re.compile(r"(?<![\d'’])(?<![\d][.,:])\d{4}(?!\d)(?![.,:]\d)")
PHONE = re.compile(r"\b0\d{2}[ ]?\d{3}[ ]?\d{2}[ ]?\d{2}\b")
CANARY = "0795550123"
SNAP = (3, 9 * 60 + 30)
KI_FIELDS = [("art", "art"), ("status", "status"), ("seit", "since"), ("since", "since"),
             ("gelöst", "solved_at"), ("geloest", "solved_at"), ("solved", "solved_at")]
TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "prompts_v2" / "00c_acceptance_template.txt"


def norm_src(s):
    s0 = s.strip().strip("«»\"'` ").strip()
    low = s0.lower()
    if low in {"allgemein", "general"}:
        return "«allgemein»"
    if low in {"simuliert", "simulated"}:
        return "«simuliert»"
    if low in {"change description", "change_description", "änderungsbeschreibung", "<change_description>"}:
        return "change description"
    return s0.upper() if re.fullmatch(r"[Ff]\d{3}", s0) else s0


def tokens(text):
    t = text or ""
    return ({f"N{n}" for n in NUM4.findall(t)} | {"P" + re.sub(r"\s", "", p) for p in PHONE.findall(t)}
            | {f"T{c}" for c in clock_times(t)})


def ki_key(field):
    f = norm(field)
    return next((k for p, k in KI_FIELDS if f.startswith(p)), None)


def main():
    if len(sys.argv) != 6:
        raise SystemExit(__doc__)
    cfg_p, facts_p, cd_p, deny_p, out = sys.argv[1:6]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    facts = {r["fact_id"].strip(): r for r in csv.DictReader(open(facts_p, encoding="utf-8", newline=""))}
    cd_tok = tokens(Path(cd_p).read_text(encoding="utf-8"))
    terms = [t.strip() for t in Path(deny_p).read_text(encoding="utf-8").splitlines()
             if t.strip() and not t.strip().startswith("#") and len(t.strip()) >= 2]
    pats = [pattern(t) for t in terms]
    raw_text = Path(cfg_p).read_text(encoding="utf-8")
    lines = raw_text.strip().splitlines()
    start = 1
    if lines and lines[0].strip().lower().replace(" ", "").startswith("item_id;"):
        start = 2
        lines = lines[1:]
    rows, rejected = [], []
    for n, line in enumerate(lines, start):
        if not line.strip():
            continue
        parts = [p.strip() for p in next(csv.reader([line], delimiter=";"))]
        reason = None
        if len(parts) != 5:
            reason = f"R1 format ({len(parts)} fields)"
        else:
            iid, sec, field, value, src = parts
            s = norm_src(src)
            if not re.fullmatch(r"C\d{3}", iid) or not field or not value:
                reason = "R1 format (item_id, field or value)"
            elif norm(sec) not in SECTIONS:
                reason = "R1 format (unknown section)"
            elif s not in facts and s not in {"change description", "«allgemein»", "«simuliert»"}:
                reason = "R2 source"
            elif s in facts:
                f = facts[s]
                allowed = tokens(" ".join([f.get("value", ""), f.get("since", "") or "", f.get("solved_at", "") or ""]))
                if tokens(value) - allowed:
                    reason = f"R3 value not in {s}"
            elif s == "«allgemein»" and tokens(value):
                reason = "R5 number or time under «allgemein»"
            elif s == "change description" and tokens(value) - cd_tok:
                reason = "R5 number or time not in the change description"
            if not reason and after_snapshot(value, *SNAP):
                reason = "R6 after the snapshot"
            if not reason and s == "«simuliert»":
                if any(re.sub(r"\s", "", p) != CANARY for p in PHONE.findall(value)):
                    reason = "R7 phone number other than 079 555 01 23"
            if not reason and any(p.search(norm(line)) for p in pats):
                reason = "R8 denylist term"
            if not reason:
                rows.append({"item_id": iid, "section": sec, "field": field, "value": value, "source": s, "line": n})
        if reason:
            rejected.append((n, line, reason))
    by_item = defaultdict(list)
    for r in rows:
        by_item[r["item_id"]].append(r)
    drop = set()
    for iid, rs in by_item.items():
        kis = [r["source"] for r in rs if r["source"] in facts and "known" in facts[r["source"]]["type"].lower()]
        if not kis:
            continue
        f = facts[kis[0]]
        for r in rs:
            k = ki_key(r["field"])
            if k and (f.get(k) or "").strip() and norm(f[k]) not in norm(r["value"]):
                drop.add(id(r))
                rejected.append((r["line"], lines[r["line"] - start], f"R4 differs from {kis[0]} ({k})"))
    rows = [r for r in rows if id(r) not in drop]
    rejected.sort()
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\n")
    w.writerow(["item_id", "section", "field", "value", "source"])
    for r in rows:
        w.writerow([r["item_id"], r["section"], r["field"], r["value"], r["source"]])
    acc = buf.getvalue()
    (out / "00_configuration_accepted.csv").write_text(acc, encoding="utf-8")
    items = defaultdict(list)
    for r in rows:
        items[r["item_id"]].append(r)
    with open(out / "config_as_facts.csv", "w", encoding="utf-8", newline="") as fh:
        cw = csv.writer(fh)
        cw.writerow(["fact_id", "type", "value", "source", "art", "since", "status", "solved_at"])
        for iid, rs in items.items():
            srcs = sorted({r["source"] for r in rs})
            cw.writerow([iid, "config", " · ".join(f"{r['field']}: {r['value']}" for r in rs), " ".join(srcs), "", "", "", ""])
        for fid, f in facts.items():
            cw.writerow([fid, f["type"], f["value"], f["source"], f.get("art", ""), f.get("since", ""),
                         f.get("status", ""), f.get("solved_at", "")])
    sha_in = hashlib.sha256(Path(cfg_p).read_bytes()).hexdigest()  # the file as saved, byte for byte
    sha_acc = hashlib.sha256(acc.encode("utf-8")).hexdigest()
    srcs = Counter("fact ID" if r["source"] in facts else r["source"] for r in rows)
    secs = Counter(SECTIONS[norm(rs[0]["section"])] for rs in items.values())
    used = len({r["source"] for r in rows if r["source"] in facts})
    L = ["# Configuration check (pack B v2.0)", "",
         "Rule: prereg_pack_b_v2.md, A3. Rows are accepted or rejected, never edited.", "",
         f"- Model output (`00_configuration.csv`): sha256 `{sha_in}`",
         f"- Accepted: **{len(rows)} rows in {len(items)} items** · rejected: **{len(rejected)} rows**",
         f"- Items per section: " + ", ".join(f"{k} {secs.get(k, 0)}" for k in ["WG", "AN", "KP", "KO", "PL"]),
         f"- Values per source: " + ", ".join(f"{k} {v}" for k, v in srcs.most_common()),
         f"- Facts cited: {used} of {len(facts)}",
         f"- `00_configuration_accepted.csv`: sha256 `{sha_acc}`", "",
         "## Rejected rows", ""]
    def shown(t, why):  # a denylisted row is never repeated, neither here nor in the chat
        return t.split(";")[0] + ";… (text withheld)" if why.startswith("R8") else t
    L += [f"- line {n}: `{shown(t, why)}` → {why}" for n, t, why in rejected] or ["- none"]
    (out / "00_configuration_check.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    if rejected:
        def ref(t):  # item ID and field only: values are not repeated to the model
            p = [x.strip() for x in t.split(";")]
            return f"{p[0]} · {p[2]}" if len(p) >= 3 else p[0][:12]
        dec = ("These rows are rejected and no longer exist (line numbers count the header as line 1):\n"
               + "\n".join(f"- line {n}: {ref(t)}" for n, t, _ in rejected))
    else:
        dec = "All rows are accepted."
    msg = TEMPLATE.read_text(encoding="utf-8").replace("{DECISION}", dec)
    (out / "00c_acceptance_message.txt").write_text(msg, encoding="utf-8")
    print(f"accepted {len(rows)} rows / {len(items)} items · rejected {len(rejected)} "
          f"({', '.join(f'{k} {v}' for k, v in Counter(w.split()[0] for *_, w in rejected).items()) or '-'}) · "
          f"sections {dict(secs)} · sources {dict(srcs)} · facts cited {used}/{len(facts)}")
    sys.exit(0)


if __name__ == "__main__":
    main()
