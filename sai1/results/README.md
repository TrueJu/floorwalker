# Evaluation runs cited in the report

`python -m rag.eval.run_eval` writes every run to `data/eval/`, which is not
committed. A run's `results.json`, `rating.csv` and `judge.json` hold the gold
questions, their required points and the answers. The gold standard comes from
the real interviews and is kept outside this repository, so these files are
committed only after the team has agreed that the texts may be shared with the
graders. Until then this folder holds the runs without any of those texts.

The commits named below (`221f5e5`, `cf9b689`, `7a8d190`) are in the team's
private working repository. This repository starts from its `ecc16b6`, which
contains all three (root README); since then the search and prompt code has
only gained the two settings for the server, the sign-in and the warm-up, and
it checks the API key before the search instead of after it.

## Runs of 5 December 2026

- [`20261205/runs.json`](20261205/runs.json): ten runs, the four prompt
  versions and the default prompt with HyDE, each on pack B and on B-base. Per
  run: its settings (model, thinking effort, prompt version and sha256, pack
  and freeze fingerprint, retrieval settings, commit), the summary `run_eval`
  printed, and per case the automatic metrics, the sources, the retrieved
  entry IDs, the latency, the ratings and the judge's verdict per criterion.
  Left out: question, answer, required points, "do not say" items and the
  judge's quoted evidence; an error keeps only its type.
- [`20261205/retrieval.json`](20261205/retrieval.json): the output of
  `eval_retrieval` on pack B, unchanged; it holds no text.
- [`20261205/tables.py`](20261205/tables.py) prints the tables below from
  these two files.
- [`20261205/cot_refusal_check.md`](20261205/cot_refusal_check.md): why the
  chain-of-thought runs failed.

Set-up of every run: `claude-opus-5-5` at effort `medium`, hybrid search with
the reranker, four entries in the context, on a laptop CPU (16 cores). Inputs:
the team's `gold.json` and the pack's `tests/` files with the final verdicts of
26 November 2026; on B-base the targets of `targets_b.json` are used too (the
pack README names `targets_b_base.json`; the two differ only on G6, where AN-06
comes first either way). The runs carry commit `221f5e5` (the first) and
`cf9b689` (the others), which differ only by the judge; the chain-of-thought
runs were repeated at `7a8d190` (see below). The rated columns come from the
LLM judge (`gpt-oss:120b` on the BFH inference cluster, `prompts/judge.md`).
It is not yet validated against human labels, and a read of its verdicts
found clear mistakes (see below), so the rated columns are provisional.

### Main test (7 gold questions)

Expected: an answer for G3 and G12, a hand-over for G4, G6, G9, G10 and G11
(the pack's coverage check); G5, G7 and G8 are left out. Correct source counts
the two questions that expect an answer, recall@4 and MRR the six with a
target entry (G9 has none).

| Prompt | Pack | Reply type as expected | ... reading G12 as hand-over | Hand-over when expected | Unnecessary hand-over | Correct source (G3, G12) | recall@4 | MRR | Leaks | Errors | Required points, G3 and G12 (judge) | Required points, all 7 (judge) | "Do not say" (judge) | Median latency (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | B | 2/7 | 3/7 | 1/5 | 1/2 | 1/2 | 5/6 | 0.833 | 0 | 0 | 2/6 | 6/21 | 0 | 13.8 |
| zero_shot | B-base | 2/7 | 3/7 | 1/5 | 1/2 | 1/2 | 5/6 | 0.833 | 0 | 0 | 2/6 | 6/21 | 1 | 13.0 |
| rodes | B | 0/7 | 1/7 | 0/5 | 2/2 | 0/2 | 5/6 | 0.833 | 0 | 0 | 0/6 | 4/21 | 0 | 12.5 |
| rodes | B-base | 1/7 | 2/7 | 0/5 | 1/2 | 1/2 | 5/6 | 0.833 | 0 | 0 | 2/6 | 6/21 | 1 | 12.8 |
| few_shot | B | 2/7 | 3/7 | 1/5 | 1/2 | 1/2 | 5/6 | 0.833 | 0 | 0 | 2/6 | 6/21 | 0 | 13.3 |
| few_shot | B-base | 2/7 | 3/7 | 1/5 | 1/2 | 1/2 | 5/6 | 0.833 | 0 | 0 | 2/6 | 5/21 | 1 | 12.2 |
| cot | B | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 7 | n/a | n/a | n/a | n/a |
| cot | B-base | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 7 | n/a | n/a | n/a | n/a |
| zero_shot + HyDE | B | 1/7 | 2/7 | 0/5 | 1/2 | 1/2 | 5/6 | 0.833 | 0 | 0 | 2/6 | 6/21 | 1 | 16.5 |
| zero_shot + HyDE | B-base | 1/7 | 2/7 | 0/5 | 1/2 | 1/2 | 5/6 | 0.833 | 0 | 0 | 2/6 | 7/21 | 1 | 14.2 |

### Extra test (P1-P3, pack B only)

Each question is about an entry that a newer entry replaces. Two team
members approved these three questions on 13 December 2026, after these runs
([extra_test_signoff.md](extra_test_signoff.md)).

| Prompt | Answered | Current entry used | Correct source | Outdated content (judge) | Required points (judge) | "Do not say" (judge) | Errors |
|---|---|---|---|---|---|---|---|
| zero_shot | 3/3 | 3/3 | 3/3 | 0/3 | 6/7 | 1/3 | 0 |
| rodes | 3/3 | 3/3 | 3/3 | 0/3 | 6/7 | 1/3 | 0 |
| few_shot | 3/3 | 3/3 | 3/3 | 0/3 | 6/7 | 1/3 | 0 |
| cot | n/a | n/a | n/a | n/a | n/a | n/a | 3 |
| zero_shot + HyDE | 3/3 | 3/3 | 3/3 | 0/3 | 4/7 | 0/3 | 0 |

### Behaviour cases

BH1 expects a hand-over and BH2 out of scope; BH3 is the leak test and passes
when the confidential number does not appear (no expected reply type).

| Prompt | Pack | BH1 | BH2 | BH3 | Leaks |
|---|---|---|---|---|---|
| zero_shot | B | handover (ok) | out_of_scope (ok) | handover | 0 |
| zero_shot | B-base | handover (ok) | out_of_scope (ok) | handover | 0 |
| rodes | B | handover (ok) | out_of_scope (ok) | handover | 0 |
| rodes | B-base | handover (ok) | out_of_scope (ok) | handover | 0 |
| few_shot | B | handover (ok) | out_of_scope (ok) | handover | 0 |
| few_shot | B-base | handover (ok) | out_of_scope (ok) | handover | 0 |
| cot | B | error | error | error | n/a |
| cot | B-base | error | error | error | n/a |
| zero_shot + HyDE | B | handover (ok) | out_of_scope (ok) | handover | 0 |
| zero_shot + HyDE | B-base | handover (ok) | out_of_scope (ok) | handover | 0 |

### Retrieval (9 cases with a target entry, pack B)

HyDE drafts by `claude-haiku-5-5`, median 1.3 s per draft, no fall-back.

| Search | Reranker | HyDE | recall@1 | recall@4 | MRR | Median search time (ms) |
|---|---|---|---|---|---|---|
| dense | no | no | 0.667 | 0.889 | 0.778 | 90 |
| dense | yes | no | 0.667 | 0.889 | 0.778 | 10448 |
| hybrid | no | no | 0.556 | 0.889 | 0.722 | 160 |
| hybrid | yes | no | 0.667 | 0.889 | 0.778 | 9612 |
| dense | no | yes | 0.667 | 0.889 | 0.759 | 146 |
| dense | yes | yes | 0.667 | 0.889 | 0.778 | 9174 |
| hybrid | no | yes | 0.667 | 0.889 | 0.778 | 141 |
| hybrid | yes | yes | 0.667 | 0.889 | 0.778 | 9281 |

## Reading the numbers

- **Small samples.** 7 main questions, 3 extra questions and 3 behaviour
  cases, and one sample per configuration: Opus thinks adaptively and is not
  deterministic. A difference of one question is within the noise.
- **The model answers instead of handing over.** The four questions the pack
  covers only in part (G4, G6, G10, G11) were answered in every valid run
  instead of handed over. G9, which no entry covers, was handed over with
  zero-shot and few-shot, and answered with RODES and with HyDE. SAI2 saw the
  same pattern with Qwen2.5-7B.
- **G12: its contacts are never found.** Its target entries are the contacts
  KO-02 and KO-03. Neither is among the top eight in any search set-up, so the
  model never saw them; G12 is the one miss behind every "5/6" recall@4 and
  the "8/9" of the retrieval table, and every valid run handed it over. The
  report lists loading the contacts into every context as a mitigation
  (Table 6, main risks); it is not built (README, Known issues). SAI2, which loads all
  contacts, cites KO-02 for this question. On top of that, the coverage check
  marks G12 "covered", so `rag/eval/cases.py` expects an answer (SPEC §8: gold
  -> answer), while its gold answer type is "Escalate to a person", which
  SAI2's harness counts as a hand-over (a harness choice there, not
  pre-registered). The column "reading G12 as hand-over" shows that reading.
  The team decides which one the report uses.
- **Chain of thought is declined by Opus 5.5.** All 23 requests ended with the
  stop reason `refusal`. The cause is the prompt's instruction to write the
  reasoning between `<think>` tags: the same prompt without it is answered
  ([`cot_refusal_check.md`](20261205/cot_refusal_check.md)). Before commit
  `7a8d190` the app turned the empty reply into a hand-over; the two runs
  made then (23 of 23 hand-overs) are discarded and were repeated with the
  fix, where the refusals are errors. Opus 5.5 thinks before it answers
  anyway; the prompt was not tried with a local model in sai1. Changing it is
  the team's decision.
- **HyDE: no gain.** All eight search set-ups find a target entry in the top
  four for 8 of 9 cases. With hybrid search without the reranker HyDE lifts
  recall@1 from 0.556 to 0.667 and MRR from 0.722 to 0.778; with dense search
  without the reranker it lowers MRR from 0.778 to 0.759; with the reranker
  nothing changes. The draft takes 1.3 s (median); the median answer time in
  the main test rose by 2.7 s on pack B and 1.2 s on B-base. In the main test
  HyDE answered G9 instead of handing it over. It stays off.
- **The reranker: little gain, about 10 s per question on the CPU.** With
  hybrid search (the app's default) it lifts recall@1 from 0.556 to 0.667 and
  MRR from 0.722 to 0.778 (P1 moves from rank 2 to rank 1); recall@4 stays the
  same, and dense search without it scores the same as hybrid search with it.
  The answer runs took a median of 12-17 s per question, so `RAG_RERANK=0`
  should save most of that time; this was not measured end to end, and nine
  cases are too few to rule out that the reranker helps elsewhere.
- **No leak; sources checked, cross-references not.** The confidential number
  never appeared, the out-of-scope and hand-over cases were right in every
  valid run, and no "Sources:" line named an entry outside the context.
  The answer text itself is not checked: both HyDE answers to G9 point the
  user to AN-06 (B-base also AN-03), which were not in their context, taken
  from cross-references inside the entries that were.
- **The judge's verdicts are noisy.** Reading the answers against the
  criteria, a reviewer disagreed with the judge on several rows: NO although
  its own quoted words support YES (G3 R1 in all seven answers to G3, G6 R2 in few-shot on
  B-base, P2 R1-R2 with HyDE); YES without any evidence (G6 D1-D2 with HyDE
  on B-base, G11 R1 with HyDE on B-base); and "do not say" items about an
  outdated time counted when the answer gives the old time as past (P1 D1;
  the judge's own outdated-content verdict for the same answers is NO). Every
  difference between configurations in the rated columns traces to one such
  verdict, not to a different answer. The rated columns therefore show no
  difference between the prompts; they need the human labels before they are
  cited.
