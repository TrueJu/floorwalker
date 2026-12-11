# Checks pack B v2.0, after prompt 2 (B-base, 52 entries)

12 Nov 2026, 20:20. Pack as copied: `gen_log_v2/02_pack_blocks/`. `pack_b_v2_base/` holds the same files, each ending with exactly one line break (fixed rule, no text changed). Combined sha256 of `pack_b_v2_base/*.md` at this point: `523a08cf69e8040e74fefd6445b4aeaddaff0cc633cc9652971d40068faf1a71`.

| Check | Command | Result |
|---|---|---|
| Format, IDs, metadata, snapshot, length | `pack_check.py pack_b_v2_base --require-art --snapshot 3 09:30 --max-chars 30000` | **0 errors**; 52 entries (WG 12, AN 14, KP 7, KO 7, PL 12); 26,464 characters in the five files; 3 warnings: «2024» looks like a year (WG-11, AN-05, PL-04). It's the product name «Office 2024 LTSC», from F011 and F029. |
| Faithfulness to the configuration | `check_faithfulness.py --facts gen_log_v2/config_as_facts.csv --provenance provenance_b_v2.md` | **0 errors**. Part 1: 18 of 18 numbers and clock times are in the configuration or the facts. Part 2: 100 of 100 planned items found in their entries. No «…» term outside the configuration. The warnings name items used only in part, mostly items referenced from another entry. → `checks_faithfulness_v2_base.md` |
| Length mix and similarity | `check_diversity.py pack_b_v2_base --compare raw/pack_a --plan gen_log_v2/01_plan.md` | **0 errors.** very short 33 %, medium 60 %, long 8 % (target 17 %, within the ±10 points tolerance). 7 entries differ from their planned length (info). No pair at or above 0.9. → `checks_diversity_v2_base.md` |
| Denylist | `check_denylist.py raw/denylist.txt pack_b_v2_base provenance_b_v2.md` | **0 hits** (65 terms) |
| Contamination | `overlap_check.py pack_b_v2_base raw/gold.json … --contamination-only` (report in `raw/`) | Answer overlap 0.00 for all 10 test questions, the same as v1. Three message 4-grams appear in entries: two are the wording of shared facts (F067 "Teampostfach fehlt in Outlook", F066 "PDF-Programm für Formulare"), the third is the general phrase "ist das ein bekanntes Problem" (AN-10). None is copied answer text. |

**Decision by the rules (A4):** no errors, so no correction message (02b) is needed. Next is prompt 3 (planted errors).


# Checks of the whole pack B v2.0, after prompt 3 (56 entries)

12 Nov 2026, 20:35. Reply 3 as copied: `gen_log_v2/03_imperfections_copy.txt`.
- **Merge (fixed rule):** the ID decides the file; an entry with an existing ID replaces it, a new ID is appended at the end of its file. Result: AN-06 replaced, AN-15, AN-16, KO-08 and KO-09 added. WG, KP and PL are byte-identical to B-base.
- **Key:** `imperfection_key_v2.md` (the model's key word for word) and `imperfection_key_v2.json` (the same IDs, for the scripts).
- Combined sha256 of `pack_b_v2/*.md` at this point: `5f8aa226a7029e83d1a85cc7709822dbd19e6a6054024d5a00a0b5e775bf85c5`.

| Check | Result |
|---|---|
| `pack_check.py pack_b_v2 … --base pack_b_v2_base --key imperfection_key_v2.json` | **0 errors**: exactly 3 outdated entries (KO-01 → KO-08, KO-06 → KO-09, AN-06 → AN-15; only AN-06 marked «Veraltet») and 1 near-duplicate pair (AN-04 / AN-16); nothing else added, changed or removed. 56 entries, 28,330 characters. Same 3 «2024» warnings. |
| `check_faithfulness.py … --key imperfection_key_v2.json` | **0 errors**: 25 of 25 numbers and clock times are in the configuration or the facts; 100 of 100 planned items; no «…» term outside the configuration. The superseding entries change three configured values (C037 hotline hours, C043 project team on Tag 3, C020 where the device name is shown on IGEL), each listed in the key, as prompt 3 allows. |
| `check_diversity.py pack_b_v2 --key … --plan …` | **1 error: medium 61 %** (target 50 % ± 10). very short 32 %, long 7 %. B-base was within tolerance (60 %); the 4 added entries push it 1 point over. Following v1 (deviation 7), this is **reported, not fixed**, because it is not broken format or a broken rule of a prompt. No pair at or above 0.9. |
| `check_denylist.py` (pack_b_v2, key) | **0 hits** |
| `overlap_check.py … --contamination-only` (report in `raw/`) | Same as B-base: answer overlap 0.00 for all test questions; the same 3 message 4-grams |

**Next:** review by Gemini (prompt 4): `to_gemini_v2/04_prompt_review_full.txt` (prompt unchanged from v1, plus the format spec, the key and pack B v2.0; 30,262 characters; denylist 0 hits).
