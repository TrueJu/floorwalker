"""Diversity check (Long et al., 2024: direct evaluation of diversity in length, topic and style).

Usage:
  python check_diversity.py pack_b [--compare pack_a] [--key imperfection_key.md] [--plan gen_log/01_plan.md]
         [--threshold 0.9] [--model BAAI/bge-m3] [--no-embed] [--tol 10] [--out checks_diversity.md]

Reports per pack:
  - length distribution of the written entries against the targets (1/3 very short, 1/2 medium,
    1/6 long; ±--tol points). Very short = at most 2 sentences or list items; long = at least 7 lines
    or 9 sentences/list items; medium = everything in between.
  - mean pairwise similarity between entries, and every pair above --threshold.
    With sentence-transformers installed, bge-m3 embeddings are used (the prototype's embedding model);
    otherwise a TF-IDF fallback is used and marked as such (its values are not comparable with bge-m3).
  - with --plan: entries whose measured length class differs from the planned one (info only).
Errors (exit code 1, first pack only): length shares outside the tolerance; a pair above the
threshold that is not in the imperfection key. Pairs from the key are allowed: the near-duplicate
pair and each outdated entry with its superseding entry (both cover the same topic).
"""
import argparse
import math
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pack_check import parse  # noqa: E402
from pack_utils import entry_text, norm, parse_key  # noqa: E402

TARGETS = {"very short": 1 / 3, "medium": 1 / 2, "long": 1 / 6}


def units(body):
    lines = [x for x in body.splitlines() if x.strip()]
    items = sum(1 for x in lines if re.match(r"\s*(?:[-*•]|\d+[.)])\s+", x))
    prose = " ".join(x for x in lines if not re.match(r"\s*(?:[-*•]|\d+[.)])\s+", x))
    sentences = len(re.findall(r"[.!?](?:\s|$)", prose)) or (1 if prose.strip() else 0)
    return len(lines), sentences + items


def length_class(body):
    n_lines, n_units = units(body)
    if n_units <= 2:
        return "very short"
    if n_lines >= 7 or n_units >= 9:
        return "long"
    return "medium"


def tfidf_vectors(texts):
    docs = [Counter(re.findall(r"[a-zäöü0-9]{3,}", norm(t))) for t in texts]
    df = Counter(w for d in docs for w in d)
    n = len(docs)
    vecs = []
    for d in docs:
        v = {w: c * math.log((1 + n) / (1 + df[w])) + 0.0 for w, c in d.items()}
        s = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({w: x / s for w, x in v.items()})
    return vecs


def cosine_sparse(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(w, 0.0) for w, x in a.items())


_MODEL = {}


def similarities(texts, model_name, no_embed):
    if not no_embed and _MODEL.get(model_name) is not False:
        try:
            if model_name not in _MODEL:
                from sentence_transformers import SentenceTransformer
                _MODEL[model_name] = SentenceTransformer(model_name)
            emb = _MODEL[model_name].encode(texts, normalize_embeddings=True)
            sims = {(i, j): float((emb[i] * emb[j]).sum()) for i, j in combinations(range(len(texts)), 2)}
            return sims, f"{model_name} embeddings"
        except Exception as ex:  # noqa: BLE001
            _MODEL[model_name] = False
            print(f"note: embeddings unavailable ({type(ex).__name__}); using the TF-IDF fallback", file=sys.stderr)
    vecs = tfidf_vectors(texts)
    return {(i, j): cosine_sparse(vecs[i], vecs[j]) for i, j in combinations(range(len(texts)), 2)}, "TF-IDF fallback (not comparable with bge-m3)"


def planned_lengths(plan_path):
    from check_attributes import colmap, length_class as planned_class
    from pack_utils import id_table, read_text
    header, rows = id_table(read_text(plan_path))
    cm = colmap(header)
    out = {}
    for r in rows:
        if "length" in cm and cm["length"] < len(r):
            out[r[cm["id"]].strip("* `")] = planned_class(r[cm["length"]])
    return out


def report(pack_dir, a, allowed_pairs, is_main):
    entries = parse(pack_dir)
    lines, errors = [f"## {pack_dir}", ""], []
    classes = Counter(length_class(e["body"]) for e in entries)
    total = sum(classes.values()) or 1
    lines.append(f"Entries: {len(entries)}")
    lines.append("")
    lines.append("| Length | Entries | Share | Target |")
    lines.append("|---|---|---|---|")
    for c, t in TARGETS.items():
        s = classes[c] / total
        lines.append(f"| {c} | {classes[c]} | {s:.0%} | {t:.0%} |")
        if is_main and abs(s - t) * 100 > a.tol:
            errors.append(f"length {c}: {s:.0%} is more than {a.tol:.0f} points away from {t:.0%}")
    if is_main and a.plan:
        plan = planned_lengths(a.plan)
        diff = [f"- {e['id']}: planned {plan[e['id']]}, measured {length_class(e['body'])}" for e in entries
                if plan.get(e["id"]) and plan[e["id"]] != length_class(e["body"])]
        lines += ["", f"Entries whose measured length differs from the plan ({len(diff)}, info only):"] + (diff or ["- none"])
    texts = [entry_text(e) for e in entries]
    sims, method = similarities(texts, a.model, a.no_embed)
    mean = sum(sims.values()) / len(sims) if sims else 0.0
    lines += ["", f"Mean pairwise similarity: {mean:.3f} ({method})", ""]
    high = sorted(((s, entries[i]["id"], entries[j]["id"]) for (i, j), s in sims.items() if s >= a.threshold), reverse=True)
    lines.append(f"Pairs at or above {a.threshold}:")
    lines += [f"- {x} – {y}: {s:.3f}" for s, x, y in high] or ["- none"]
    if is_main:
        for s, x, y in high:
            if frozenset((x, y)) not in allowed_pairs:
                errors.append(f"pair {x} – {y} ({s:.3f}) is above {a.threshold} but is not a pair in the imperfection key")
    lines.append("")
    return lines, errors, mean


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("--compare")
    ap.add_argument("--key")
    ap.add_argument("--plan")
    ap.add_argument("--threshold", type=float, default=0.9)
    ap.add_argument("--model", default="BAAI/bge-m3")
    ap.add_argument("--no-embed", action="store_true")
    ap.add_argument("--tol", type=float, default=10)
    ap.add_argument("--out")
    a = ap.parse_args()
    allowed = set()
    if a.key:
        k = parse_key(a.key)
        allowed = {frozenset(p) for p in k["outdated"]}
        if len(k["near_duplicate"]) == 2:
            allowed.add(frozenset(k["near_duplicate"]))
    L = ["# Diversity check", ""]
    body, errors, mean_b = report(a.pack, a, allowed, True)
    L += body
    if a.compare:
        body_a, _, mean_a = report(a.compare, a, allowed, False)
        L += body_a
        L += [f"Difference in mean similarity (first minus comparison pack): {mean_b - mean_a:+.3f}", ""]
    L += ["## Errors", ""] + ([f"- {x}" for x in errors] or ["- none"])
    out = "\n".join(L) + "\n"
    print(out)
    if a.out:
        Path(a.out).write_text(out, encoding="utf-8")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
