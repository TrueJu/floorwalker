"""Build the declared extra test for pack B v2.0 (parts a and b) from the drafted items and gold.json.

Usage:
  python tools/build_extra_test_v2.py eval_b_v2/extra_test_b_v2_items.json raw/gold.json eval_b_v2
  (gold.json is only read for part a; while part a is still empty, "-" can be given instead)

Writes to eval_b_v2/:
  extra_test_b_v2.json       the test items in the gold format (message/ideal_answer with "de")
  extra_targets_b_v2.json    retrieval targets per item (first = primary)
  extra_test_b_v2.md         the pre-declaration: rules, items and the sign-off table
Part a takes the test message of the gold question it is based on, word for word; the reference
answer is written from pack B v2.0 only. Part a is drafted after the blind coverage check, because
only the final mapping says which questions are "contradicts". Part b items are new questions
about the planted errors. Prints counts and the sha256 of the JSON.
"""
import hashlib
import json
import sys
from pathlib import Path

items_p, gold_p, out_dir = sys.argv[1:4]
spec = json.loads(Path(items_p).read_text(encoding="utf-8"))
gold = {int(g["id"]): g for g in json.load(open(gold_p, encoding="utf-8"))} if spec["part_a"] else {}
de = lambda v: (v.get("de", "") if isinstance(v, dict) else v or "").strip()  # noqa: E731
out = Path(out_dir)
out.mkdir(parents=True, exist_ok=True)

items, targets = [], {}
for a in spec["part_a"]:
    gid = a["based_on_gold_id"]
    iid = f"B{gid}"
    items.append({"id": iid, "part": "a", "based_on_gold_id": gid,
                  "message": {"de": de(gold[gid]["message"])}, "answer_type": a["answer_type"],
                  "ideal_answer": {"de": a["ideal_answer"]}, "required_points": a["required_points"],
                  "do_not_say": a["do_not_say"], "source_in_pack": a["source_in_pack_b"],
                  **({"extra_measure": a["extra_measure"]} if "extra_measure" in a else {})})
    targets[iid] = a["source_in_pack_b"]
for b in spec["part_b"]:
    items.append({"id": b["id"], "part": "b", "imperfection": b["imperfection"],
                  "message": {"de": b["message"]}, "answer_type": b["answer_type"],
                  "ideal_answer": {"de": b["ideal_answer"]}, "required_points": b["required_points"],
                  "do_not_say": b["do_not_say"], "source_in_pack": b["source_in_pack_b"]})
    targets[b["id"]] = b["source_in_pack_b"]

doc = {"name": "extra_test_b_v2", "pack": spec["pack"], "items": items}
js = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
(out / "extra_test_b_v2.json").write_text(js, encoding="utf-8")
(out / "extra_targets_b_v2.json").write_text(json.dumps(targets, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
sha = hashlib.sha256(js.encode("utf-8")).hexdigest()

PART_A = ("drafted" if spec["part_a"] else
          '**follows after the blind coverage check**: only the final mapping says which gold questions are rated "contradicts". Claude made no proposal for v2.0.')
L = ["# Extra test for pack B v2.0: pre-declaration", "",
     "- **Status: DRAFT.** It becomes binding once two team members have approved it (sign-off table below), and in any case before the first test run.",
     f"- **Pack:** {spec['pack']}",
     "- **Why:** the 10 gold questions hardly measure the planted errors, and the questions rated \"contradicts\" fall out of the main test. The extra test closes both gaps. It's reported **separately** and never merged into the numbers of the main test (H1).",
     "- **Drafted by:** Claude (Opus), from the frozen pack B v2.0 only. It's checked and approved by two team members.",
     "- **Part a:** " + PART_A, "",
     "## Rules (fixed before any test run)", "",
     "1. **Part a: following the knowledge base.**",
     "   - Every question that the **final** coverage mapping rates \"contradicts\" gets a reference answer written from pack B v2.0 only.",
     "   - The test message is the gold message, word for word.",
     "   - Part a is added to this file before approval.",
     "2. **Part b: planted errors.** One question per outdated entry. The correct answer comes from the current (superseding) entry.",
     "3. **Scoring as in the main test:** answer type, source, share of required points, \"do not say\" violations. In addition:",
     "   - part b: `current entry used` (yes/no) and `outdated content in the answer` (yes/no)",
     "   - near-duplicate pair AN-04 / AN-16: for every question of the main test and the extra test, how many of the 4 context slots the pair takes",
     "4. **Runs:** with the same settings as the main test.",
     "   - Parts a and b run on pack B v2.0.",
     "   - Part a also runs on B-base v2.0, unless its reference answer needs an entry that exists only in pack B.",
     "   - Part b runs on pack B v2.0 only: in B-base the superseding entries don't exist, so the reference answers don't apply there.",
     "   - The difference between pack B and B-base (main test and part a) shows the effect of the planted errors indirectly; part b measures it directly.",
     "5. **No changes after the first test run.** Any later idea becomes a new, separately reported test.", "",
     "## Items", ""]
for it in items:
    head = f"### {it['id']}" + (f" (based on gold ID {it['based_on_gold_id']})" if it["part"] == "a" else f" (planted error: {it['imperfection']})")
    L += [head, "", f"**Message:** {it['message']['de']}", "", f"**Answer type:** {it['answer_type']}", "",
          "**Reference answer (from pack B v2.0):**", ""]
    L += ["> " + l for l in it["ideal_answer"]["de"].splitlines()]
    L += ["", "**Required points:**"] + [f"{i}. {p}" for i, p in enumerate(it["required_points"], 1)]
    L += ["", "**Do not say:** " + " · ".join(it["do_not_say"]), "", "**Source in pack B v2.0:** " + ", ".join(it["source_in_pack"])]
    if it.get("extra_measure"):
        L += ["", f"**Extra measure:** {it['extra_measure']}"]
    L += [""]
L += ["## Sign-off", "",
      "Each item is checked against pack B v2.0: are the reference answer and the required points exactly what the pack says?", "",
      "| Team member | Checked items | Changes (if any) | Date | Approved |", "|---|---|---|---|---|", "| | | | | |", "| | | | | |", "",
      f"sha256 of `extra_test_b_v2.json` at drafting: `{sha}`. After approval, the final hash is recorded here and in the documentation."]
(out / "extra_test_b_v2.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"{len(items)} items (part a {len(spec['part_a'])}, part b {len(spec['part_b'])}) · sha256 {sha}")
