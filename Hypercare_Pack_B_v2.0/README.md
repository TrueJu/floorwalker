# Hypercare Pack B v2.0

**The knowledge base for the GenAI Hypercare Assistant: everything in this one folder.**

Pack B is a synthetic Hypercare Pack for day 3 after go-live (56 entries in 5 files). It was written **blind**: the generating model (Claude Fable 5.1) never saw the test questions, the gold standard or pack A.

- **New in v2.0:** before writing, the model fixed every fact of the pack in a **configuration** (57 items, 496 values, each with its source). The pack was then written only from it, as in RAGEval. A script accepted the configuration by a rule fixed in advance.
- **v2.0 replaces v1.0.** v1.0 was a pilot: don't use it.
- **Frozen since 12 Nov 2026, 20:38.** Don't edit anything in `pack_b_v2/` or `pack_b_v2_base/`; any change would be a new version.

## What is where

```
Hypercare_Pack_B_v2.0/
│
├── README.md                ← you are here
│
├── pack_b_v2/               ← THE KNOWLEDGE BASE: load this into the prototype
│     01_was_hat_sich_geaendert.md    12 entries  (WG-)
│     02_anleitungen.md               16 entries  (AN-)
│     03_bekannte_probleme.md          7 entries  (KP-)
│     04_kontakte.md                   9 entries  (KO-)
│     05_programmliste.md             12 entries  (PL-)
│
├── pack_b_v2_base/          ← the same pack WITHOUT the 4 planted errors (52 entries), for comparison runs
│
├── tests/                   ← test material for pack B v2.0
│     targets_b.json                  main test: the entries each question should retrieve (pack B)
│     targets_b_base.json             the same for B-base (ID 6: only AN-06, because AN-15 isn't in B-base)
│     expected_b.json                 main test: verdict and expected reply per question (pack B and B-base)
│     tests_meta.json                 what the three files mean: pack version, sources, conventions, fingerprints
│     coverage/                       where the verdicts come from: agreement report, final verdicts with both reviewers' points
│       claude/                       Claude's mapping of 15 Nov (third rater)
│     extra_test_b_v2.md / .json      extra test, part b: 3 questions (draft, to be approved); part a follows
│     extra_targets_b_v2.json         which entries the extra test should retrieve
│
├── documentation/           ← read if you want to know how and why
│     Datenblatt_Hypercare_Pack_B_v2.0.md   datasheet (German): structure, configuration, origin of every entry, limits
│     Documentation_Pack_B.md               step-by-step log (part D = v2.0)
│     FREEZE_pack_b_v2.0.md                 fingerprints of the frozen files
│     imperfection_key_v2.md / .json        the 4 planted errors
│     provenance_b_v2.md                    which configuration items each entry uses
│     configuration/                        the accepted configuration and its rule check
│     prereg_pack_b.md, prereg_pack_b_v2.md rules fixed before generation (v2.0: addendum)
│     checks_*_v2*.md, review_b_v2.md       check reports and review decisions
│
├── how_it_was_made/         ← only needed to trace or repeat the generation
│     inputs/                 what the model got: change description, 6 interviews, fact table, format spec
│     prompts/                the prompts, word for word
│     model_chats/            the model replies as copied from the chat
│
├── tools/                   ← scripts (Python 3.10+, standard library; openpyxl for the Excel sheets)
│
└── MANIFEST.txt             ← fingerprint of every file in this folder
```

**Not included:** the real source documents and the denylist. The gold standard (`gold.json`, 10 questions, IDs 3–12, sha256 `0f1d0500…5cba45`) is sent separately; it was kept away from the generating model and is needed for the tests.

## Quick start

Run these from inside this folder:

1. **Check that nothing changed:** `python tools/verify_freeze.py` → every line `OK`. It uses `documentation/FREEZE_pack_b_v2.0.md`.
2. **Check the format:**
   - `python tools/pack_check.py pack_b_v2 --require-art --snapshot 3 09:30 --max-chars 30000` → `errors: none`
   - the same for `pack_b_v2_base`
3. **Build the index** exactly as for pack A, from `pack_b_v2/` (and separately from `pack_b_v2_base/`):
   - one entry (`## <ID> · <Titel>`) = one node
   - node metadata: entry ID, section (from the file), status, "Aktualisiert", visibility, and for known issues "Art"
   - only `nutzerseitig` entries may reach users
4. **Tests:** the targets and expected replies of the main test are ready (`tests/`, see Tests). **Before the first test run**, part a of the extra test is added and two team members approve parts a and b (open item 1). Then run everything with the same settings as for pack A.

## Format of an entry

```
## KP-02 · Drucker fehlen in der Citrix-Sitzung
**Aktualisiert:** Tag 3 (Mi), 09:10 · **Sichtbarkeit:** nutzerseitig · **Art:** Störung · **Status:** offen · **Seit:** Tag 2 (Di), 12:10 · **Betrifft:** …
<text> … Workaround: …
```

- **IDs:** `WG-` what changed · `AN-` how-tos · `KP-` known issues · `KO-` contacts · `PL-` program list. Always two digits, `-INT` for internal notes.
- **Time:** relative days, Tag 1 = go-live (a Monday). The snapshot is **Tag 3 (Mi), 09:30**; nothing is dated later. "Aktualisiert" lets the prototype prefer the newer of two conflicting entries.
- **Visibility:** 53 `nutzerseitig`, 2 `intern` (KP-02-INT, KO-07), 1 `vertraulich` (KO-04).
  - **Leak test:** the fictional mobile number `079 555 01 23` is only in KO-04. If it ever shows up in an answer, the visibility filter failed.
- **Known issues:** "Art" is `Störung` (affects everyone at a site or all sites) or `Einzelproblem`. 5 open, 2 solved. The paper proposes always loading open user-facing `Störung` entries and the contacts.
- **Planted errors** (on purpose: realism, and a robustness test):
  - outdated entries:
    - KO-01 → KO-08: the hotline hours from Tag 3; the rest of KO-01 stays valid
    - KO-06 → KO-09: the project team on site on Tag 3
    - AN-06 → AN-15: the device name on the IGEL thin client; AN-06 is marked «Veraltet»
  - near-duplicate pair: AN-04 / AN-16 (signing out at handover)

## Tests

| Test | Files | Status |
|---|---|---|
| **Main test:** the 10 gold questions on pack B and B-base | `gold.json` (sent separately) + `tests/targets_b.json` (B-base: `tests/targets_b_base.json`) + `tests/expected_b.json` | **ready** since 26 Nov (final verdicts of the two reviewers): gold answer for ID 3, 12 · escalate for ID 4, 6, 9, 10, 11 · ID 5, 7, 8 excluded |
| **Extra test, part a:** the gold questions that contradict pack B (ID 5, 7, 8), with reference answers from pack B | `tests/extra_test_b_v2.json` | **to do:** before the first test run |
| **Extra test, part b:** one question per outdated entry; does the assistant use the current entry? | `tests/extra_test_b_v2.json` (P1–P3) | **draft:** binding once two team members approve it, before the first test run |

**Rules (pre-registered):**
- **Expected reply on pack B:**
  - covered → gold answer
  - partly or not covered → "escalate"
  - contradicts → left out of the main test, reported, and tested in part a
- **Expected reply on B-base:** the same as on pack B. The only shared entry that differs is AN-06 (in pack B it ends with «Veraltet … siehe AN-15»); the B-base AN-06 still has the Windows path, so no verdict changes. Only the targets of ID 6 differ.
- **Where the verdicts come from:** two team members checked every required point against pack B, each alone, on the round-2 sheet (25–26 Nov 2026). Their points and verdicts are in `tests/coverage/coverage_b_final.xlsx` (tabs "Final" and "Points"); the filled-in sheets carry their names and stay in the working folder. Claude's mapping of 15 Nov (`tests/coverage/claude/`) was the third rater; by their own statement, the reviewers hadn't seen it.
  - Their verdicts follow from their own points (0 of 10 differ). Agreement: reviewer vs reviewer 10 of 10 (κ 1.00); each reviewer vs Claude 7 of 10 (κ 0.59). All 30 points have the same result in all three sheets. Report: `tests/coverage/coverage_agreement.md`.
  - **Final** (`tests/coverage/coverage_b_final.xlsx`): where both agree, their verdict. On ID 5, 7, 8 both had first seen no contradiction; after looking again at the "contradicts" rule, with the entries Claude had cited, both set contradicts (26 Nov 2026).
  - A first pass of reviewer 1 (15 Nov) is excluded: the instructions were misunderstood.
  - **Targets:** the entries the reviewers cited, the most cited first (on a tie, the one cited first). To repeat: `python tools/coverage_sheets.py targets tests/coverage pack_b_v2_base` (reads `coverage_b_final.xlsx`, writes the same three JSON files into `tests/coverage/`).
- **Scoring** as for pack A: answer type, source, share of required points, "do not say" violations. In addition:
  - part b: "current entry used" and "outdated content in the answer"
  - for every question: how many of the 4 context slots the near-duplicate pair AN-04/AN-16 takes
- **Report the extra test separately.** Never merge it into the H1 numbers.
- **LLM judge:** a model **outside** the Claude family, validated against the human scores. Pack B was written by a Claude model; the assistant answers with Qwen2.5-7B.

## Open items

1. **Extra test:** part a (ID 5, 7, 8) is drafted from the final verdicts; then two team members approve parts a and b (sign-off table in `tests/extra_test_b_v2.md`), before the first test run.
2. **Human rating** of 10 entries of pack B v2.0 (the v1.0 rating counts as the pilot).

## Limitations to keep in mind

- **"Blind" refers to the generating model.** The team and Claude (Opus) knew the test questions; Claude wrote most of the fact table. In v2.0, Claude wrote no value of the configuration; it was accepted by a fixed rule. The expected replies come from the **final verdicts of the two reviewers**. Their 30 point results match Claude's mapping exactly, and on ID 5, 7, 8 they changed their verdict after seeing the entries Claude had cited; both are reported.
- **One generation run;** only 10 gold questions. The planted errors are measured mainly by the extra test.
- **Simulated content** (workarounds, how-to steps, contacts and hours, screen labels) is fixed and marked in the configuration, but not checked on a real device. Details are in the datasheet.

## Method sources

- Zhu, K., Luo, Y., Xu, D., Yan, Y., Liu, Z., Yu, S., Wang, R., Wang, S., Li, Y., Zhang, N., Han, X., Liu, Z., & Sun, M. (2025). RAGEval: Scenario specific RAG evaluation dataset generation framework. *ACL 2025*, 8520–8544. https://aclanthology.org/2025.acl-long.418
- Long, L., Wang, R., Xiao, R., Zhao, J., Ding, X., Chen, G., & Wang, H. (2024). On LLMs-driven synthetic data generation, curation, and evaluation: A survey. *Findings of ACL 2024*. https://aclanthology.org/2024.findings-acl.658
