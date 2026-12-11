"""Overlap check for the Hypercare Pack (test fairness, leakage and contamination).

Usage:
  Full check (pack A, or pack B once targets_b.json exists):
    python overlap_check.py <pack_dir> <gold.json> <out.md> [--targets targets.json]
  Contamination only (pack B on Monday, before any targets exist):
    python overlap_check.py pack_b gold.json checks_contamination.md --contamination-only
  Clean-input check (any text files, e.g. the input package; plan step 5):
    python overlap_check.py input_b gold.json checks_input_overlap.md --raw

gold.json: [{"id": 1, "msg_de": "<test message>", "ideal_de": "<gold ideal answer>"}, ...]
  (the prototype's keys "message" and "ideal_answer" work too)
targets.json: {"1": ["KP-01"], "2": ["AN-01", "WG-04"], ..., "8": []}; the first ID is the primary target.
Without --targets, the pack-A targets below are used.

Full check:
1. BM25 (German Snowball stemmer, stopwords removed) over the user-facing entries:
   rank of the target entry for each of the 12 test messages, score margin to the best non-target.
2. Lexical coverage: share of a test message's content stems that occur in the target entry,
   compared with the best distractor.
3. Leakage: share of the gold ideal answer's word 5-grams that appear verbatim in the target entry,
   and any 4-gram copied from a test message into any entry.
Contamination only / raw: for every test question, the share of the gold answer's 5-grams that occur
anywhere in the corpus, the documents that contain them, and any 4-gram of the test message.
Report only: nothing is changed.
Lexical only: a dense (bge-m3) check follows in the prototype's retrieval test.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pack_check import parse  # noqa: E402

STOP = set("""aber alle allem allen aller alles als also am an ander andere anderem anderen anderer anderes auch auf aus bei
bin bis bitte bist da damit dann das dass dein deine dem den der des dessen die dies diese diesem diesen dieser dieses doch
dort du durch ein eine einem einen einer eines einmal er es etwas euch euer für gegen gewesen hab habe haben hat hatte hätte
ich ihm ihn ihnen ihr ihre im in indem ins ist ja jede jedem jeden jeder jedes jetzt kann kein keine können man manche mein
meine mich mir mit muss nach nicht nichts noch nun nur ob oder ohne sehr sein seine sich sie sind so solche soll sondern
sonst über um und uns unser unter vom von vor war waren warum was weil weiter welche wenn wer werde werden wie wieder will
wir wird wo wurde zu zum zur zwar zwischen hallo danke gruss guten morgen tag mal schon heute gestern sehr""".split())

TARGETS = {1: ["KP-01"], 2: ["AN-01", "WG-04"], 3: ["KP-02"], 4: ["AN-02", "WG-02"], 5: ["PL-01", "PL-02"],
           6: ["AN-03"], 7: ["AN-04"], 8: [], 9: ["KP-04"], 10: ["AN-05"], 11: ["KP-03"], 12: ["KO-02"]}
TEXT_SUFFIXES = {".md", ".txt", ".csv", ".tsv", ".json"}


def words(t):
    return re.findall(r"[a-zäöüA-ZÄÖÜ0-9]+", t.lower().replace("ß", "ss"))


def ngrams(ws, n):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


GOLD_ALIASES = {"msg_de": ["msg_de", "message", "msg"], "ideal_de": ["ideal_de", "ideal_answer", "ideal"]}


def load_gold(path):
    """gold.json with the keys msg_de/ideal_de, or the prototype's keys message/ideal_answer
    (plain text or {"de": ..., "en": ...}; the German text is used)."""
    def text(v):
        if isinstance(v, dict):
            v = v.get("de", "")
        return v if isinstance(v, str) else ""

    gold = {}
    for g in json.load(open(path, encoding="utf-8")):
        g = dict(g)
        for key, names in GOLD_ALIASES.items():
            g[key] = next((text(g[n]) for n in names if text(g.get(n)).strip()), "")
            if not g[key]:
                raise SystemExit(f"{path}: entry {g.get('id')} has none of the keys {names}")
        gold[int(g["id"])] = g
    return gold


def raw_docs(root):
    p = Path(root)
    files = [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_SUFFIXES)
    return [(str(f.relative_to(p) if p.is_dir() else f.name), f.read_text(encoding="utf-8", errors="replace")) for f in files]


def contamination(docs, gold, title):
    """docs: list of (name, text). Gold-answer 5-grams and test-message 4-grams found in the corpus."""
    grams5 = [(name, ngrams(words(t), 5)) for name, t in docs]
    grams4 = [(name, ngrams(words(t), 4)) for name, t in docs]
    all5 = set().union(*[g for _, g in grams5]) if grams5 else set()
    L = [f"# {title}", "", f"Documents: {len(docs)}. Report only: nothing is changed.", "",
         "| ID | Share of gold-answer 5-grams found anywhere | Shared | Gold 5-grams | Documents with hits |",
         "|---|---|---|---|---|"]
    copies = []
    for qid in sorted(gold):
        g = gold[qid]
        ig = ngrams(words(g.get("ideal_de", "")), 5)
        shared = ig & all5
        hits = sorted({name for name, gs in grams5 if ig & gs})
        L.append(f"| {qid} | {len(shared) / max(len(ig), 1):.2f} | {len(shared)} | {len(ig)} | {', '.join(hits) or '–'} |")
        m4 = ngrams(words(g.get("msg_de", "")), 4)
        for name, gs in grams4:
            h = m4 & gs
            if h:
                copies.append(f"- ID {qid} → {name}: " + "; ".join(f"«{' '.join(x)}»" for x in sorted(h)[:3]))
    L += ["", "## Test messages: word 4-grams found in the documents", ""] + (copies or ["- none"])
    L += ["", "Explain every hit in checks_b.md: shared real facts (e.g. system names) are expected; copied answer text is not."]
    return "\n".join(L) + "\n"


def full_check(pack_dir, gold, targets):
    from rank_bm25 import BM25Okapi
    import snowballstemmer
    stem = snowballstemmer.stemmer("german")

    def stems(t):
        return [stem.stemWord(w) for w in words(t) if w not in STOP and len(w) > 1]

    entries = [e for e in parse(pack_dir) if e["meta"].get("Sichtbarkeit") == "nutzerseitig"]
    ids = [e["id"] for e in entries]
    texts = [e["title"] + " " + e["body"] for e in entries]
    docs = [stems(t) for t in texts]
    bm25 = BM25Okapi(docs)
    rows, leak_rows, copy_rows, flags = [], [], [], []
    for qid in sorted(gold):
        g = gold[qid]
        q = stems(g["msg_de"])
        scores = bm25.get_scores(q)
        order = sorted(range(len(ids)), key=lambda i: -scores[i])
        rank = {ids[i]: r + 1 for r, i in enumerate(order)}
        top3 = ", ".join(f"{ids[i]} ({scores[i]:.1f})" for i in order[:3])
        tg = [t for t in targets.get(qid, []) if t in ids]
        qset = set(q)
        cov = {e: len(qset & set(docs[ids.index(e)])) / max(len(qset), 1) for e in ids}
        if tg:
            prim = tg[0]
            best_ok = min(rank[t] for t in tg)
            best_other = max(scores[i] for i in range(len(ids)) if ids[i] not in tg)
            margin = scores[ids.index(prim)] / best_other if best_other > 0 else float("inf")
            dist_cov = max(cov[e] for e in ids if e not in tg)
            rows.append((qid, prim, rank[prim], best_ok, f"{margin:.2f}", f"{cov[prim]:.2f}", f"{dist_cov:.2f}", top3))
            if rank[prim] == 1 and margin >= 2.0 and cov[prim] >= 0.6:
                flags.append(f"ID {qid}: possibly too easy (rank 1, margin {margin:.2f}, coverage {cov[prim]:.2f})")
            if best_ok > 4:
                flags.append(f"ID {qid}: no acceptable target in the BM25 top 4 (best rank {best_ok}); lexically hard, dense retrieval must carry it")
            iw = words(g["ideal_de"])
            tw = words(texts[ids.index(prim)])
            ig, tgset = ngrams(iw, 5), ngrams(tw, 5)
            share = len(ig & tgset) / max(len(ig), 1)
            leak_rows.append((qid, prim, f"{share:.2f}", len(ig & tgset), len(ig)))
            if share >= 0.30:
                flags.append(f"ID {qid}: {share:.0%} of the gold answer's 5-grams appear verbatim in {prim} (leakage risk for the generation evaluation)")
        else:
            rows.append((qid, "(none)", "-", "-", "-", "-", f"{max(cov.values()):.2f}", top3))
        m4 = ngrams(words(g["msg_de"]), 4)
        for e, t in zip(ids, texts):
            hit = m4 & ngrams(words(t), 4)
            if hit:
                copy_rows.append((qid, e, "; ".join(" ".join(h) for h in sorted(hit)[:3])))
    for r in copy_rows:
        flags.append(f"ID {r[0]}: question 4-gram copied into {r[1]}: «{r[2]}»")

    L = ["# Overlap check: Hypercare Pack vs. test questions", "",
         f"User-facing entries indexed: {len(ids)}. Method: BM25 with German Snowball stemmer, stopwords removed (lexical only).", "",
         "## 1. Retrieval difficulty (BM25) and lexical coverage", "",
         "| ID | Primary target | Rank of primary | Best rank of any acceptable target | Margin primary / best other | Coverage target | Max coverage distractor | Top 3 |",
         "|---|---|---|---|---|---|---|---|"]
    L += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    L += ["", "Margin > 1: the target scores above every non-target; margin ≥ 2 with coverage ≥ 0.6 counts as possibly too easy. Coverage: share of the question's content stems found in the entry.", "",
          "## 2. Leakage: gold ideal answer → pack (word 5-grams)", "",
          "| ID | Target | Share of gold 5-grams in target | Shared | Gold 5-grams |", "|---|---|---|---|---|"]
    L += ["| " + " | ".join(str(x) for x in r) + " |" for r in leak_rows]
    L += ["", "## 3. Test messages copied into the pack (word 4-grams)", ""]
    L += [f"- ID {r[0]} → {r[1]}: «{r[2]}»" for r in copy_rows] or ["- none"]
    L += ["", "## Flags", ""] + ([f"- {f}" for f in flags] or ["- none"])
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack_dir")
    ap.add_argument("gold")
    ap.add_argument("out")
    ap.add_argument("--targets")
    ap.add_argument("--contamination-only", action="store_true")
    ap.add_argument("--raw", action="store_true")
    a = ap.parse_args()
    gold = load_gold(a.gold)
    if a.raw:
        out = contamination(raw_docs(a.pack_dir), gold, f"Clean-input check: {a.pack_dir} vs. gold answers and test messages")
    elif a.contamination_only:
        docs = [(e["id"], e["title"] + "\n" + e["body"]) for e in parse(a.pack_dir)]
        out = contamination(docs, gold, f"Contamination check: {a.pack_dir} vs. gold answers and test messages")
    else:
        targets = TARGETS
        if a.targets:
            targets = {int(k): v for k, v in json.load(open(a.targets, encoding="utf-8")).items()}
        out = full_check(a.pack_dir, gold, targets)
    Path(a.out).write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
