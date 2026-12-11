# Review pack B v2.0: team decisions

- **Review:** prompt 4, unchanged from v1, with Gemini in a new chat, 12 Nov 2026, ~20:25. The reply is saved unchanged in `gen_log_v2/04_review_copy.txt`. Model: Gemini with automatic model selection, thinking mode "high" (the app doesn't show the exact model).
- **Checked by:** `tools/verify_review.py`, which tests whether each quoted text exists and in which entry. All 3 quotes exist exactly in the cited entry.
- **Criteria for accepting a finding** (prereg_pack_b_v2.md, A4; the same as in v1):
  1. the quoted text exists in the cited entry
  2. the problem is real and falls under the review scope: contradiction, technical plausibility, format, or language for non-technical staff
  3. the fix solves it without adding a new fact and without creating a new contradiction
- **Rules:**
  - the entries in the imperfection key stay untouched (no finding concerns them)
  - accepted fixes are applied word for word to `pack_b_v2` and `pack_b_v2_base` alike, so the two still differ only in the key entries
  - the configuration is not changed

| # | Entry | Finding (short) | Check | Recommendation | Team decision |
|---|---|---|---|---|---|
| 1 | WG-05 | contradiction: two logins "am Laptop wie am Thin Client", but the IGEL thin clients only have the Citrix login (WG-07, AN-01) | The quote exists. The contradiction is real and unplanned; it already sits in configuration item C005 («Betrifft: … (Laptop und Thin Client)», «simuliert»), and the rule check (R1–R8) doesn't test consistency between items. The fix adds no fact: it matches WG-08 / C008 (Windows thin clients: Windows login, then Citrix) and creates no contradiction. | **accept** | **accept** |
| 2 | KP-02 | a long, rambling sentence is unsuitable language | The quote exists. Prompt 2 asked for exactly one rambling entry (day-3 realism), and the sentence is understandable. The fix drops the affected groups and turns «an allen Standorten» into «standortweit», which changes the meaning. | reject (2, 3) | **reject** |
| 3 | WG-12 | circular reference WG-12 ↔ PL-12 | The quote exists. Neither entry promises instructions; both say the guide follows after activation, and PL-12 adds information. The fix adds a new fact (the guide "wird Ihnen zugestellt") and repeats the sentence. | reject (2, 3) | **reject** |

**Applied:** WG-05 «am Laptop wie am Thin Client.» → «am Laptop sowie am Windows-Thin-Client.» in `pack_b_v2/01_was_hat_sich_geaendert.md` and `pack_b_v2_base/01_was_hat_sich_geaendert.md`.

**Deviation from the configuration:** WG-05 now names a subset of C005's "Betrifft" value (only the Windows thin clients). It is listed in the datasheet.

**Checks after the change:** pack_check (B-base, and pack B against B-base and the key) 0 errors; faithfulness 0 errors (25/25 values, 100/100 items); denylist 0 hits.
