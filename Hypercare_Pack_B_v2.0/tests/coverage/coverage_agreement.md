# Coverage pack B: agreement of the reviewers

- **Pack:** pack B v2.0. Round 2: the sheets of 25 Nov 2026, with the same rules as Claude's mapping.
- **Reviewer 1:** a team member, the same person as in the excluded first pass (sheet labelled "reviewer 2"; points 25 Nov, verdicts 26 Nov 2026). "Seen Claude's mapping before?": no (passed on by the author).
- **Reviewer 2:** a second team member (sheet labelled "reviewer 1"; 26 Nov 2026). "Seen Claude's mapping before?": no (passed on by the author).
- **Claude:** the mapping of 15 Nov 2026 (`claude/coverage_v2_claude_mapping.json`), as the third rater.
- **Sheets:** the filled-in sheets carry the reviewers' names and stay in the working folder (`eval_b_v2/returned/`); their points and verdicts are in `coverage_b_final.xlsx` (tabs "Final" and "Points").
- **Points:** all 30 points have the same result (yes / no / n/a) in all three sheets; the cited entries differ only on ID 4, point 2 (reviewer 2 without PL-04).
- The agreement below is on the reviewers' independent verdicts, before "Final".

Questions: 10. 4 categories = covered / partly / not covered / contradicts; 3 outcomes = gold answer / escalate / excluded (what decides the test).

| Pair | Agreement, 4 categories | Cohen's κ | Agreement, 3 outcomes | Cohen's κ |
|---|---|---|---|---|
| Reviewer 1 vs reviewer 2 | 100% | 1.00 | 100% | 1.00 |
| Reviewer 1 vs Claude | 70% | 0.59 | 70% | 0.52 |
| Reviewer 2 vs Claude | 70% | 0.59 | 70% | 0.52 |

With 10 questions κ is unstable; report it together with the agreement in percent.

| ID | Reviewer 1 | Reviewer 2 | Claude (proposal) | Same? |
|---|---|---|---|---|
| 3 | covered | covered | covered | yes |
| 4 | partly covered | partly covered | partly covered | yes |
| 5 | covered | covered | contradicts | yes |
| 6 | partly covered | partly covered | partly covered | yes |
| 7 | covered | covered | contradicts | yes |
| 8 | not covered | not covered | contradicts | yes |
| 9 | not covered | not covered | not covered | yes |
| 10 | partly covered | partly covered | partly covered | yes |
| 11 | partly covered | partly covered | partly covered | yes |
| 12 | covered | covered | covered | yes |

## Consistency: verdict vs. the reviewer's own points

Rule ('How to' sheet): all counting points yes → covered; some → partly covered; none → not covered; n/a doesn't count; contradicts is a separate call and isn't derived.

- all verdicts follow from the points

## Final (entered by the two reviewers, 26 Nov 2026)

- Signed sheet: `coverage_b_final.xlsx` (working folder: `eval_b_v2/returned/coverage_b_final_signed_2026-11-26.xlsx`), sent by the author.
- Where both reviewers agree, "Final" is their verdict (pre-registered rule).
- **ID 5, 7, 8:** both reviewers first had covered / covered / not covered; Claude had contradicts. After looking again at the "contradicts" rule, with the entries Claude had cited, both set **contradicts**. Reasons on the sheet: ID 5 «Must not say»; ID 8 «Because it's a known problem». The second «Must not say» is in the row of ID 6 (whose verdict is unchanged), and ID 7 has no reason; no line with both names was added.
- **Result:** covered 2 (ID 3, 12) · partly covered 4 (ID 4, 6, 10, 11) · not covered 1 (ID 9) · contradicts 3 (ID 5, 7, 8) → gold answer 2, escalate 5, excluded 3. The same as Claude's mapping on all 10 questions.
