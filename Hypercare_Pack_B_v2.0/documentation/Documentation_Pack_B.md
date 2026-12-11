# Synthetic Data Creation: Documentation (Pack B)

Updated after every completed step. Contains no real names, prices or data from the raw document.

---

## Decisions

| Date | Decision |
|---|---|
| 8 Nov 2026 | **Method:** we adapted RAGEval (Zhu et al., 2025), with "facts first", and use Long et al. (2024) as the general framework (generation → curation → evaluation). Plan: Pack_B_Plan_v3.8. |
| 9 Nov 2026 | **Generation model:** Claude Fable 5.1 (team decision). The paper states that both packs come from the Claude model family. Fable runs in a new chat outside the SAI2 project, without memory. |
| 9 Nov 2026 | **Dates:** relative days only. Tag 1 = go-live, counted as a fictional Monday, so the real date cannot be traced. |
| 9 Nov 2026 | **Role of the inputs:** the change description and the end-user interviews (E01–E04, S01, S02) are (1) sources for the fact table (RAGEval: configuration) and (2) background in the prompt (Long et al.: task specification). They are **not** seed documents in RAGEval's sense: the schema is the prototype's entry format, because no real knowledge base existed. |
| 9 Nov 2026 | **Deviations from plan v3.8:** (1) the generation model is a Claude model, although the plan rules one out; (2) the model runs in the claude.ai chat, not through the API; (3) the four inputs are embedded in prompt 1 instead of attached; (4) the fact table also holds changes that only the interviews state. |
| 10 Nov 2026 | **Further deviations:** (5) the lost chat was restored by replaying the saved exchange, not by a re-run; (6) the markdown was restored from rendered copies by a fixed rule; (7) the length mix of the finished pack misses the target for long entries and is reported, not fixed. |
| 10 Nov 2026 | **Review:** the team rejected all 13 findings from Gemini, so pack B stays exactly as the model wrote it. |
| 10 Nov 2026 | **Permission (b):** granted in writing to put pack B into the paper's appendix and the ZIP. |
| 11 Nov 2026 | **Rebuild as v2.0:** pack B v1.0 becomes the **pilot**. The reason: in the model's own provenance table, 46 of the 55 base entries are «simuliert», 39 of them only «simuliert», and these values were invented while writing, without a fixed source. v2.0 adds RAGEval's **configuration step before writing**: schema → configuration (all facts fixed, invented values marked «simuliert») → rule check → plan → pack → imperfections. Rules: `prereg_pack_b_v2.md`. |
| 11 Nov 2026 | **v2 decisions (team):** (1) acceptance of the configuration by a fixed rule only (`check_config.py`, R1–R8), with no human judgement and no content written by the team or Claude; (2) the model gives every output in code blocks, so the markdown survives copying; (3) v1.0 is archived unchanged in `archive_v1_pilot\`, and was never handed to the prototype team. |
| 11 Nov 2026 | **Human steps of the two papers checked; v2 plan kept unchanged (team).** Not done in v2, and reported as deviations in the datasheet: RAGEval's human refinement of the schema (§3.1; in our adaptation `format_spec` is the human-made schema), a human sample check of faithfulness (Long et al. §3.3.1), RAGEval's rating set-up (3 annotators, 1–5 on four criteria) and its 0–5 correctness rating of generated answers. The human rating uses the v1 form. |
| 12 Nov 2026 | **v2 review and freeze (team):** of Gemini's 3 findings, WG-05 is accepted (an unplanned contradiction about the logins on IGEL thin clients, fixed in both folders); KP-02 and WG-12 are rejected. The length mix of the whole pack (61 % medium, 1 point over the tolerance) is reported, not fixed, as in v1. Pack B v2.0 frozen at 20:38. |
| 12 Nov 2026 | **Hand-over v2.0** prepared like v1 (`Hypercare_Pack_B_v2.0\` and ZIP), with datasheet B v2.0, blind coverage sheets and part b of the extra test. The prototype team builds the index; tests wait for the coverage check and the approval of the extra test. |
| 15 Nov 2026 | **Coverage v2.0 by Claude (team decision):** after reviewer 1's first pass couldn't be used, the team decided that Claude replaces both human reviewers. This deviates from the pre-registration (A5: blind check by two team members, Cohen's κ): there is no human check and no agreement measure, and Claude isn't blind to the gold standard. Reported as a deviation and a limitation. |
| 25 Nov 2026 | **Coverage, round 2 (team):** the coverage check is done by two human reviewers after all, blind to Claude's mapping, which becomes the third rater (D12). Reviewer 1's first pass of 15 Nov is **excluded** (instructions misunderstood): kept unchanged in `eval_b_v2\returned\excluded\`, not used in any result, reported (D13). |
| 9 Nov 2026 | **Anonymisation:** local, on our own computer (option A). The raw document was not processed by an AI model; it was once attached to the chat by mistake, not opened, and only moved to `raw\`. |

## Setup (9 Nov 2026)

- **Working folder** `ProjectPaper\SAI2_PackB`:
  - `raw\`: real documents, never shared, not in the ZIP
  - `input_b\`: only what the model gets
  - `gen_log\`: everything from the model chat
  - `tools\`, `templates\`
- **Scripts:** anonymisation (`anonymise.py`: extract, prefill, apply, strip, review), fact table (`facts_from_xlsx.py`), timelines, and checks for format, faithfulness, attributes, diversity, denylist and overlap.

## Log

### Step 1: change description ✓ (9 Nov 2026)
- **Source:** the real change description, an offer-like PDF of 13 pages (about 38,800 characters of text).
- **Replacements:** 52 terms, 119 replacements in total.
  - prices, contact details, server names and people removed
  - company names → "der IT-Partner" / "die Organisation"
  - project dates → relative days (Tag −65 … Tag −5); one unrelated date about 10 years earlier removed
- **Commercial content:** passages removed by hand, then the remaining price words and amounts removed by script (74 sentences, 56 lines). The result was compared side by side and checked by hand.
- **Final checks:**
  - denylist (52 terms): 0 hits
  - price words, amounts, calendar dates, e-mails, URLs, phone numbers, content after Tag 3: 0
- **Result:** `input_b\change_description.md`, 440 lines, about 19,800 characters.
- **Second-person check:** a team member found nothing that identifies the organisation.

### Step 2: fact table (in progress)
- `facts_b.xlsx` created, with dropdowns, an instruction sheet, and the six "Generische Namen" values entered as ordinary rows.
- **2a ✓ (9 Nov 2026):** the anonymised interviews E01–E04, S01 and S02 are in `input_b\` as UTF-8 text. The expert interviews X01–X03 were deliberately excluded.
  - Check: six different files, no e-mails, URLs or phone numbers, 0 denylist hits.
  - One file had been saved twice under two names; this was corrected.
- **2b ✓ (9 Nov 2026):** changes and systems from the change description entered into the fact table (source `change description`, line reference in `note`).
  - Done by Claude (Opus) in this chat. Safeguards: only facts the anonymised change description states, each with its line reference; nothing from pack A, the gold standard or the expert interviews; no answers or workarounds.
  - **25 rows:** 18 changes (Citrix-IGEL variant, Pflegedokumentation as a Citrix application, Citrix Remote Access, Office 2024 LTSC in Citrix, Microsoft 365 on administration devices, new laptops with Windows 11, thin clients with Windows 11 or IGEL OS, docking station, keyboard and mouse, monitors, rollout per site, BYOD) and 7 systems.
  - **Removed:** 2 rows about the archive solution, because the document only offers it and doesn't confirm it.
  - **Reworded:** BYOD as "vorgesehen" (planned), exactly as the document says.
  - **Finding:** the change description is a "Statement of Difference" (line 28). It lists only the differences to the original offer, so major user-visible changes may be missing. The team adds them as `source = team`.
- **Minimisation of the change description ✓ (9 Nov 2026):** everything the model doesn't need was removed; line numbers were kept, so the line references stay valid. Backup in `raw\`.
  - removed: 22 footers, 22 headers, 8 table-of-contents lines, 12 model codes, 8 quantity lines, 6 further quantities
  - the product name of the nursing documentation → "Pflegedokumentation" (5×); the product name was added to the denylist
  - result: about 13,600 characters (before: about 19,800)
  - denylist check: 0 hits
- **Permission (a) ✓ (9 Nov 2026):** written permission to send the anonymised change description to an AI model.
- **2c ✓ (9 Nov 2026):** roles, teams, places, systems and known problems from the six interviews entered into the fact table (source `E0x` / `S0x`, line references in `note`). Done by Claude (Opus), with the same safeguards as 2b.
  - **38 rows:** 9 teams and roles, 3 places, 6 changes, 7 systems, 7 working-practice values, 6 known issues.
  - **Changes stated in the interviews** (Windows 11 start menu and right-click menu, programs via the Company Portal, self-setup of new laptops, two sign-ins, the nursing documentation started via Citrix) were added as `change` rows with the interview as source, because the change description lists only the differences to the original offer.
  - **Known issues: titles only,** each with Art and who is affected; no solutions or workarounds in the fact table. Art by the rule (Störung = everyone at one or more sites): Citrix printers missing → Störung; team mailbox missing in Outlook → Störung (it affects a whole team at once, not single users); the other four → Einzelproblem.
  - The interviews' own solutions (for example the workarounds the service desk gave) were deliberately **not** turned into facts.
  - **Check:** `facts_from_xlsx.py` → 67 rows, 0 errors. By source: change description 23, interviews 38, team 6. Known issues: 6 (4 Einzelproblem, 2 Störung).
- **Prepared for steps 4 and 7 (9 Nov 2026):**
  - `input_b\format_spec.md` (plan part B1)
  - prompts 1–4 as text files in `templates\prompts\` (plan parts B3–B6, word for word), plus a **fixed reply to the model's sense check**, so that nobody answers it ad hoc
  - `tools\build_prompts.py`: builds prompt 1 with all four inputs embedded in the tags the prompt names, and a manifest with the sha256 of every file
  - **Model copy only:** the interview header lines (appendix number, calendar dates, duration, transcription tool) become one line with the role; the change description's empty lines collapse. `input_b\` stays unchanged.
  - Dry run: prompt 1 about 64,000 characters; denylist 0 hits.
- **Team decisions (9 Nov 2026):**
  - **Contacts, hours and site names:** Fable proposes them in its sense check, marked «simuliert»; the team approves them.
  - **Missing changes:** we go ahead with the change description plus the changes the interviews state; we don't add the original offer.
- **Step 2 ✓:** `input_b\facts_b.csv`, 67 rows, 0 errors.

### Step 3: timelines ✓ (9 Nov 2026)
- `make_timelines.py input_b\facts_b.csv --seed 42`: 6 known issues, 2 solved, 4 open, all before Tag 3, 09:30.
- A second run with the same seed gave the same file (same sha256).

### Step 4: input package ✓ (9 Nov 2026)
- `input_b\` holds only: the change description, E01–E04, S01, S02, `facts_b.csv`, `format_spec.md` (plus a readme that isn't sent).
- No X01–X03, gold standard, pack A or datasheet A. Denylist: 0 hits in `input_b\` and in `to_fable\`.

### Step 6: pre-registration ✓ (9 Nov 2026, 17:54)
- `prereg_pack_b.md`, sha256 `b312adaf…cace28`, written before the first prompt.
- **Contents:**
  - generation model Fable 5.1; reviewer: a Gemini model
  - the fixed sense-check reply, and the rule for accepting «simuliert» facts
  - scoring rules, imperfections, length targets, re-run rule, freeze

### Step 7: model session prepared ✓ (9 Nov 2026)
- `to_fable\` holds prompt 1 (with the four inputs, about 64,000 characters), the sense-check reply, prompts 2–4, and `manifest.txt` with the sha256 of every file.
- `gen_log\00_setup.md` lists the chat settings to fill in.

### Step 5: clean-input check ✓ (9 Nov 2026, 19:05)
- `gold.json` copied into `raw\` by the team (10 test questions, IDs 3–12).
- `overlap_check.py` now also reads the prototype's gold format (`message` / `ideal_answer` with `de` / `en`).
- **Gold answers:** at most 2% of their 5-grams appear in the input (IDs 3 and 11, in E02). Clean.
- **Test messages:** 4-gram hits in the interviews, because the test messages and the interviews come from the same end users. One hit is in the fact table: the title of the known issue "Teampostfach fehlt in Outlook", written before the gold file was in the folder. Explained, not changed.
- Every hit is explained in `checks_b.md`. **Result: go for step 8.**
- **For Tuesday:** prompt 5 says "12 test questions", but the gold file has 10.

### Step 8: prompt 1, plan ✓ (10 Nov 2026, 06:30)
- Prompt 1 was sent to Fable 5.1 unchanged. Fable's sense check had 5 assumptions, none of them contradicting the inputs (single go-live, devices per group, where programs run, few contacts, workarounds marked «simuliert»). The fixed reply was sent word for word.
- **Plan:** 55 entries (WG 12, AN 18, KP 8, KO 7, PL 10), saved in `gen_log\01_plan.md`. The table was copied from the chat as tab-separated text and turned into a markdown table without changing any cell; the raw copy is kept.
- **«simuliert» facts:** 6 proposed (F068–F073: service desk, its mailbox, key users for reception/administration and finance, on-call service, laptop setup time); all accepted by the pre-registered rule.
  - Added to `input_b\facts_b.csv`, now 73 rows. The version from before prompt 1 is kept.
  - From now on `facts_b.csv` is the master: don't regenerate it from `facts_b.xlsx`, because that renumbers the fact IDs.
  - Note: F073 (setup up to 60 minutes) matches a detail from interview E02.
- **Checks:** `check_attributes.py` 0 errors; lengths 36/47/16% (targets 33/50/17%); 3 intern/vertraulich; latest time Tag 3, 09:25; all 6 known issues as in the fact table; 20 of 22 changes in "Was hat sich geändert" (not used: administration users with the nursing documentation in Citrix, and rollout per site); denylist 0 hits.
- **Result: go for prompt 2,** no re-run.
- **Incident (10 Nov 2026, 06:34):** the Fable chat (incognito) was lost before prompt 2. Prompts 2 and 3 belong to the same session.
  - **Decision:** not a re-run of prompt 1. A new chat gets one message (`to_fable\02_restore_prompt_pack.txt`, built by `tools\build_restore.py`) that replays the first session word for word: prompt 1 with the inputs, Fable's sense check, our fixed reply, and Fable's plan with the «simuliert» facts. Then comes prompt 2, unchanged.
  - Only a two-sentence frame is added ("continue, don't repeat the sense check or plan").
  - **Why:** the checked and approved plan stays the same, and the re-run budget isn't spent on a technical loss. Prompt 1's file is unchanged (its sha256 matches the manifest).
  - Denylist 0 hits. Reported in the paper as a deviation.

### Step 9: prompt 2, write the pack (in progress)
- **10 Nov 2026, 06:53–07:00:** in a new chat, Fable got the restore message plus prompt 2, and wrote the pack in one go. The sense check and plan were not repeated.
- **Copy:** the pack came as rendered text (headings, bold labels and list markers were lost); the provenance table and self-check came separately. Both are saved in `gen_log\` as copied. A markdown copy (copy button) is needed for `pack_b_base\`.
- **Provenance:** 55 entries, the same fact IDs and sources as the plan.
- **First checks** (on a temporary markdown version of the rendered copy):
  - format 0 errors (the warnings about «2024» are the product name Office 2024)
  - 28,881 characters (under 30,000)
  - all workarounds there; denylist 0 hits
- **Faithfulness: no-go.**
  - KP-03-INT has two clock times that aren't in the fact table (meeting 08:30, vendor reply by 12:00).
  - WG-01 doesn't contain F010 (Citrix-IGEL), and KP-02-INT doesn't contain the value of F064, although the provenance lists both.
  - The other hits are heuristic warnings or general screen labels in «» («Abmelden», «Alle Apps» …).
- **Team decision:** a targeted fix, not a full re-run. One fixed message in the same chat (`templates\prompts\02b_prompt_correction.txt`) asks for corrections of only these 3 entries, with everything else unchanged. It counts as the one re-run of prompt 2 (reason: fidelity rule broken) and is logged.
- **Fix (07:08):** Fable changed only the three entries.
  - WG-01 now names the «Citrix-IGEL» variant.
  - KP-02-INT now names «Gerät wird eingerichtet».
  - KP-03-INT: "heute Morgen" and "im Verlauf des heutigen Tages" instead of the two clock times.
  - Provenance unchanged. Merged with `tools\merge_entries.py`.
- **Checks after the fix:** format 0 errors; 29,105 characters (under 30,000); faithfulness 100% (23 of 23 numbers and clock times in the fact table, 0 errors); denylist 0 hits. **Go for prompt 3.**
- **Markdown:** no markdown copy could be obtained, so the markdown was restored by a fixed rule (`tools\rebuild_markdown.py`): headings, bold metadata labels, and list items as `- `. Purely syntactic; no word changed. Logged in `checks_b.md`.
- **Step 9 ✓:** `pack_b_base\`, 55 entries, 29,171 characters; format, faithfulness and denylist checks all passed.

### Step 10: prompt 3, imperfections ✓ (10 Nov 2026, 07:25)
- Fable's choice:
  - outdated **AN-10 → AN-19** (Outlook im Web as the Tag-1 workaround, no longer needed after the team-mailbox fix)
  - **KP-02 → KP-07** (laptop setup: restart with a network cable). KP-02 is the one marked «Veraltet».
  - **WG-11 → WG-13** (Windows Hello only after the stabilisation phase)
  - near-duplicate pair **AN-08 / AN-20** (finding the device name)
- `pack_b\`: 59 entries, 29,928 characters. The check against `pack_b_base` with the key: exactly 3 + 1 imperfections, nothing else changed. 0 errors.
- **Note for step 13:** KP-02 became a short pointer to KP-07 and no longer holds its old content.

### Step 11: automated checks ✓ (10 Nov 2026, 07:40)
- Format 0 errors; denylist 0 hits; faithfulness 0 errors (the only value not in the fact table, 08:05, is in the outdated KP-02).
- **Contamination:** 0 gold-answer 5-grams in pack B; two test-message 4-grams, both the names of known issues from the fact table.
- **Diversity:** mean similarity 0.054 (pack A 0.060; TF-IDF, because bge-m3 isn't installed); no pair ≥ 0.9.
- **Length distribution: no-go.** Measured very short 41%, medium 54%, long 5% (target 17%). The plan met the targets, but six entries planned as long measure as medium by the approximate measure.
  - No re-run is left for prompt 2, and hand edits aren't allowed, so the deviation is reported.
  - Pack A for comparison: 8/88/4%.
- Results in `checks_b.md`, `checks_faithfulness.md` and `checks_diversity.md`. The contamination report is in `raw\`, because it quotes test messages.

### Step 12: review with Gemini ✓ (10 Nov 2026, 17:32)
- `to_gemini\04_prompt_review_full.txt`: prompt 4 (B6) unchanged, plus the format spec, the imperfection key and pack B (31,860 characters; sha256 `dec7fd0e…43a4ca`). Denylist 0 hits.
- **Gemini's reply:** 13 findings, saved unchanged in `gen_log\04_review_copy.txt`.
- **Model:** Gemini with automatic model selection in the app. The exact model isn't shown, so the paper reports this as a limitation (`gen_log\04_review.md`).
- **Checked** with `tools\verify_review.py`:
  - 3 findings cite the wrong entry, 1 quotes text that isn't in the pack, 1 changes nothing, and 1 goes against the pre-registered design (vertraulich → intern)
  - none concerns the imperfection key
- **Recommendation in `review_b.md`:** accept 1 (PL-01: «veröffentlichte Anwendung» → plain language), reject 12. Each is judged by three criteria set before deciding.

### Step 13: team decisions ✓ (10 Nov 2026)
- **All 13 findings rejected,** including PL-01, which Claude had recommended: the team doesn't want pack B changed after generation. Recorded in `review_b.md`.
- Nothing changed, so the step-11 results stay valid. Checked again before the freeze: format 0 errors, denylist 0 hits, faithfulness 0 errors.

### Step 14: freeze ✓ (10 Nov 2026, 17:36)
- **Pack B v1.0** (`pack_b\`, 59 entries, 29,928 characters), combined sha256 `02f5f2e2…3d82ddb`.
- **B-base v1.0** (`pack_b_base\`, 55 entries), combined sha256 `859d6088…eba95cc`.
- Per-file values, plus the hashes of the key, provenance and fact table: `FREEZE_pack_b_v1.0.md`. The hash is also entered in `prereg_pack_b.md`.
- **Permission (b):** granted in writing.
- **From now on nobody changes pack B.**
- A reading copy is in the project (`Hypercare_Pack_B_v1.0.md`).
- Note on times: the times taken from the computer's clock are UTC; Zurich is +1 h (for example, the pre-registration at 17:54 UTC = 18:54 local).

## Part C: after the freeze

### C1: coverage mapping (prepared, 10 Nov 2026)
- The frozen pack was checked against `FREEZE_pack_b_v1.0.md`: all 5 files OK.
- `to_gemini\05_prompt_coverage_full.txt` (36,557 characters): prompt 5 from the plan, plus the 10 test questions (German message and reference answer from `raw\gold.json`) and pack B v1.0.
  - Changed from the plan: "12" → "10" test questions, because the gold file has 10.
- **Who judges:**
  - **Gemini**, a different model family, which didn't write the pack.
  - **Not Fable:** it would judge its own pack (self-preference), and the generation chat must never see the test questions.
  - **Not Claude (Opus):** the same family, and it has seen pack A and the gold standard.
  - **Then two team members** check every verdict.

### C1: coverage mapping, Gemini's verdict ✓ (10 Nov 2026, 17:47)
- **Gemini's verdict:** "covered" for all 10 questions. The reply is copied unchanged in `gen_log\05_coverage_copy.txt`.
- **Quote check** (`tools\build_coverage_sheet.py`): all 13 quotes exist in the cited entries.
  - Two questions cite outdated entries: ID 3 cites AN-10 (superseded by AN-19, which Gemini doesn't cite), and ID 10 cites KP-02 (superseded by KP-07).
  - ID 6 cites both entries of the near-duplicate pair.
- **Caution:** Gemini quotes only the pack; it doesn't show how the quotes compare with the reference answers. The human check decides.
- **`coverage_b.md`:** for each question, the test message, the reference answer, Gemini's verdict and the quotes, plus columns for reviewer 1, reviewer 2 and the final verdict.
- **How to judge, fixed before anyone judged (18:05):** the sheet now lists, for each question, the gold standard's answer type, its 3 required points (one checklist row each, per reviewer) and the "must not say" list from `gold.json`.
  - **Rule:** count only current, user-facing entries; a point about the assistant's behaviour counts as n/a. All counting points in the pack → covered; some → partly covered; none → not covered; the opposite of a point, or something from "must not say" → contradicts.
  - The first version of the sheet, not yet filled in, is kept in `gen_log\coverage_b_v1_before_checklist.md`.
- **First pass (18:35):** filled in on the old version of the sheet, without the checklist, which overwrote the new one. Kept unchanged in `gen_log\coverage_b_first_pass_reviewers.md`.
  - Verdicts: covered ID 10 and 12; partly or not covered ID 3–9 and 11; contradicts none. No "Final" column.
  - Some notes judge the quality of the reference answer ("rude", "not bad", how the process should be) instead of whether pack B contains it.
  - ID 10: "covered, but the workaround is missing", which by the rule would be partly covered.
  - **Decision:** second pass on the checklist version (`coverage_b.md`, rebuilt at 18:37).
  - **18:45:** to make filling in easier, the same content as `coverage_b.xlsx`: sheet "How to"; sheet "1 Points" (30 required points, one row each, with columns for reviewers 1 and 2); sheet "2 Verdict" (10 questions, with dropdowns for the verdicts and "Final"). The cells to fill in are yellow.
- **Next:** two team members check; then `targets_b.json` follows from the rules.

### C1: Claude's proposal (10 Nov 2026, 18:50, at the team's request)
- Checked on the frozen pack (hashes match) by the rule fixed at 18:05. Saved in `coverage_b_claude_proposal.md`.
- **Proposal:** covered ID 7, 12; partly covered → escalate ID 3, 4, 9, 11; contradicts → excluded ID 5, 6, 8, 10 (ID 10 borderline).
  - ID 5: the KP-04 workaround (a colleague's laptop) is on the gold's "must not say" list.
  - ID 6: "the name is on the label" (AN-08, AN-20) is on that list too.
  - ID 8: KP-05 lists it as a known issue, but the gold says it isn't one.
  - ID 10: KP-07 says to switch off after 60 minutes; the gold says to go to the service desk.
- **Limitation:** Claude is the same family as Fable and has seen pack A and the gold standard. So this is a proposal; two team members confirm or correct it as "Final".
- **11 Nov 2026:** the proposal was added to `coverage_b.xlsx` as grey columns: per point in sheet "1 Points", and per question with its reason in sheet "2 Verdict". The version without these columns is kept in `gen_log\coverage_b_before_claude_column.xlsx`. The frozen pack was checked again: all 10 files OK.

### Datasheet B (draft, 11 Nov 2026)
- `Datenblatt_Hypercare_Pack_B_v1.0.md`, in German like datasheet A; also in the project as `Hypercare_Pack_B_v1.0_Datenblatt.md`.
- **Contents:** profile, structure, how it was made (5 steps, two sources), inputs and fact table, generic names, simulated facts, imperfections, provenance of every entry, quality checks, retrieval targets (follow after the coverage check), deviations, limitations, files, references.
- **Next:** the team reads it; the retrieval targets are added after the coverage check.

### Review of the critique, before the hand-over (11 Nov 2026)
A reviewer's 7 points were evaluated together with the team; nothing in the frozen pack changes.
1. **Gemini review "all rejected":** now reported by category: 6 formally invalid, 6 not a real problem on checking (or the fix would create a new one), 1 valid (PL-01) but deliberately not applied, so the pack stays as generated. The reviewer's suggested wording ("9 concerned planted errors") would have been wrong: none did.
2. **+ 7. Test basis and the purpose of the planted errors:** the main test stays as pre-registered: all 10 questions are reported, and "contradicts" means excluded with its reason. **Team decision:** a separately reported **extra test**, declared before any test run (`eval_b\extra_test_b.md` / `.json`, drafted by Claude from pack B only, to be approved by two team members):
   - part a: the "contradicts" questions with reference answers from pack B (draft: B5, B6, B8, B10)
   - part b: one question per outdated entry (P1 AN-10 → AN-19, P2 WG-11 → WG-13, P3 KP-02 → KP-07)
   - plus the near-duplicate measure in B6
3. **"Blind":** stated openly. It refers to the generating model; the team and Claude knew the questions, and their influence was limited by the rules.
4. **Mapping:** **team decision:** blind check by two reviewers, each alone and without Claude's or Gemini's verdicts (`eval_b\coverage_b_reviewer1.xlsx`, `…2.xlsx`). Agreement is reported (%, Cohen's κ; person vs person and person vs Claude) with `tools\coverage_sheets.py`.
5. **"100%":** wording made precise: 23 of 23 in B-base, 24 of 25 in pack B; 6 of the 73 facts proposed by the model; only numbers and times are checked.
6. **Model family:** the assistant answers with Qwen2.5-7B, not Claude. **Team decision:** the LLM judge is a non-Claude model, validated against the human scores.
- Updated: datasheet B, slides 5–8, this documentation.

### Hand-over ZIP for the prototype ✓ (11 Nov 2026, 18:00)
- **One folder** `ProjectPaper\Hypercare_Pack_B_v1.0\` with everything the prototype needs, plus the same content as `ProjectPaper\Hypercare_Pack_B_v1.0_handover.zip` (67 files + MANIFEST, 184 KB, sha256 `756dfa50…3720f4c8`).
- **Structure:** `pack_b\` (the knowledge base), `pack_b_base\`, `tests\`, `documentation\`, `how_it_was_made\` (inputs, prompts, model chats), `tools\`, `README.md`, `MANIFEST.txt`.
- `SAI2_PackB\` stays the working folder; it isn't handed over.
- **Contents:** README (quick start), pack B and B-base, freeze record, datasheet, documentation, pre-registration, check reports, review, key, provenance, model inputs, extra test (draft), blind reviewer sheets, generation log with prompts, scripts, and a MANIFEST with the sha256 of every file.
- **Built by** `tools\build_handover_zip.py`, which stops if the pack differs from the freeze or the format check fails. `raw\` (real documents, denylist, gold standard), `to_gemini\` and the sheets with Claude's proposal are excluded.
- **Tested in the hand-over folder:** all 13 files match the freeze record; `pack_check` gives 0 errors for pack B, B-base and the key check; MANIFEST 67/67.
- **Extra test drafted:** `eval_b\extra_test_b.json` (7 items: B5, B6, B8, B10, P1–P3), sha256 at drafting `7049fb44…479ab6b`.
- **Blind reviewer sheets:** `eval_b\coverage_b_reviewer1.xlsx` and `…2.xlsx`, with no Claude or Gemini verdicts.
- **To follow as an update:** `targets_b.json`, `expected_b.json` and `coverage_agreement.md`, after the blind check.

## Part D: rebuild as pack B v2.0 (configuration step)

### D0: why, and what changes (11 Nov 2026)
- **Finding:** v1's fact table held only what the sources state. The model invented everything else (workarounds, steps, who uses which device, contact hours) while writing, so these values were never fixed or checkable before the text existed.
- **RAGEval** (Zhu et al., 2025) fixes all facts first in a configuration, invented ones included, and writes the documents only from it. Its authors don't know "the real facts" either; the configuration is fictional, but fixed and checkable.
- **v2.0 order:** schema → configuration → rule check → plan → pack → imperfections, all in one new Fable chat. Then the review (Gemini), checks, freeze, coverage, as in v1.

### D1: preparation ✓ (11 Nov 2026, 18:45)
- **Pre-registration addendum** `prereg_pack_b_v2.md`, written before the first v2 prompt, sha256 `55fd003a…82415302`, recorded in `gen_log_v2\00_setup.md`.
  - acceptance rule R1–R8
  - "broken" = no csv block, more than 25 % of rows rejected, or fewer than 40 items
  - v2 measure: share of entries whose organisation-specific values all come from the configuration
  - human rating repeated on v2.0
- **Inputs** `input_b_v2\`: the same four inputs as v1 (identical sha256). The fact table is the 67-row version from before v1's prompt 1; the v1 «simuliert» facts F068–F073 are not carried over.
- **Prompts** `templates\prompts_v2\`:
  - new: `00_prompt_configuration.txt` (schema and configuration, 50–70 items, every value with exactly one source: fact ID, change description, «allgemein» or «simuliert»), `00c_acceptance_template.txt`, `02b_correction_template.txt`
  - adapted: plan, pack and imperfections, which write only from `<konfiguration>`, with every output in code blocks
  - unchanged: the sense-check reply and the review prompt
- **Model files** `to_fable_v2\` (built by `tools\build_prompts_v2.py`, manifest sha256 `929fad16…a3e86ab2`). Before prompt 1: denylist 0 hits; input overlap with the gold standard the same as v1 (same inputs).
- **New scripts:**
  - `check_config.py`: the rule check. It writes the accepted configuration, a report and the acceptance message; it never repeats values to the model.
  - `extract_blocks.py`: splits a saved reply into its code blocks, unchanged.
  - `check_faithfulness.py` and `check_attributes.py` now also accept configuration items (C…).
- **v1.0 archived** in `SAI2_PackB\archive_v1_pilot\`: the hand-over folder (copy verified: MANIFEST 67/67, freeze OK), the ZIP, `eval_b\` and the coverage files. The v1 working files keep their names; `LIESMICH_v1_v2.txt` explains what is what.
- **Next:** generation in a new Fable chat (A1 of the addendum).

### D2: configuration ✓ (11–12 Nov 2026)
- **Chat:** a new Fable 5.1 chat, started 11 Nov 2026 shortly before 18:51. The sense check (5 assumptions) got only the fixed reply `01b`.
- **Schema:** at most 8 fields per section.
  - every section: title, updated, visibility
  - known issues add: Art, status, since, solved, affected, symptom, cause status, workaround
  - the other sections each have their own fields (e.g. how-tos: audience, device, environment, starting point, steps)
- **Configuration:** 57 items with 496 field values (WG 14, AN 14, KP 8, KO 9, PL 12). Sources:
  - «simuliert» 379
  - fact ID 93 (58 of the 67 facts cited)
  - «allgemein» 20
  - change description 4
- **Copying:** the first copy was cut short while copying (C022). The second copy of the same reply is complete; its first 170 lines are identical to copy 1. No continuation message was needed.
- **Rule check (`check_config.py`, A3):** 496 of 496 rows accepted, 0 rejected, so the configuration is not broken.
  - accepted configuration: `gen_log_v2\00_configuration_accepted.csv`, sha256 `e4a910f7…2587a04e`
  - acceptance message: `00c_acceptance_message.txt`
- **What this changes compared to v1:** every invented value (workarounds, steps, who uses which device, contacts and hours, the metadata of every entry) is now fixed and marked «simuliert» *before* writing, so the pack can be checked against it.

### D3: plan ✓ (12 Nov 2026, 19:58)
- **Messages:** the acceptance message (3), then the plan prompt (4), in the same chat.
- **Plan:** 52 entries (WG 12, AN 14, KP 7, KO 7, PL 12). Each entry lists the configuration items it uses; 55 of the 57 items are used (not used: C036, C044).
- **Check (`check_attributes.py`):** 0 errors.
  - lengths: very short 33 %, medium 50 %, long 17 %, which meets the targets exactly in the plan; whether the written pack keeps them is checked after prompt 2 (in v1 the written pack had only 5 % long entries)
  - visibility: 2 intern, 1 vertraulich
  - written by: project lead 31, service desk 16, key user 5
- **Files:** `gen_log_v2\01_plan_raw_copy.txt` (as copied) and `01_plan.md` (same table with table pipes added by a fixed rule), plus `01_plan_check.txt`.

### D4: pack written, B-base checked ✓ (12 Nov 2026, 20:20)
- **Message 5** (pack prompt), then the reply copied block by block: five files plus the provenance table, in `gen_log_v2\02_pack_blocks\`. The self-check is still to be copied.
- **B-base** `pack_b_v2_base\`: 52 entries, 26,464 characters, exactly as planned.
- **Checks** (`checks_b_v2.md`): all 0 errors.
  - format: 3 warnings for «2024», which is the product name Office 2024 LTSC
  - faithfulness to the configuration:
    - 18 of 18 numbers and times
    - 100 of 100 planned items
    - no «…» term outside the configuration
  - lengths: very short 33 %, medium 60 %, long 8 %; within tolerance (v1: 5 % long)
  - denylist: 0 hits
  - contamination: answer overlap 0.00 for all test questions; 3 message 4-grams, from shared facts or general phrasing
- **No correction message needed.** In v1 a correction (02b) was needed after this step.

### D5: planted errors, whole pack checked ✓ (12 Nov 2026, 20:35)
- **Message 6** (prompt 3). Fable chose:
  - **3 outdated entries:**
    - KO-01 → KO-08 (hotline hours from Tag 3)
    - KO-06 → KO-09 (project team on site on Tag 3)
    - AN-06 → AN-15 (where the device name is shown on the IGEL thin client)
    - only AN-06 is marked «Veraltet»; the other two can only be spotted by their timestamps
  - **1 near-duplicate pair:** AN-04 (key user, numbered steps) / AN-16 (service desk, prose)
  - every changed configured value (C037, C043, C020) is listed in the key
- **Merged** by a fixed rule into `pack_b_v2\`: 56 entries, 28,330 characters. WG, KP and PL are byte-identical to B-base.
- **Checks** (`checks_b_v2.md`):
  - format and key: 0 errors (exactly 3 + 1 planted errors, nothing else changed)
  - faithfulness: 0 errors, 25 of 25 values
  - denylist: 0 hits
  - contamination: as in B-base
  - **one deviation:** medium entries 61 % (target 50 % ± 10). B-base was within tolerance; reported as in v1, not fixed.
- **Gemini file** `to_gemini_v2\04_prompt_review_full.txt`: prompt unchanged from v1, plus the key and pack B v2.0. Denylist 0 hits.

### D6: review with Gemini and team decisions ✓ (12 Nov 2026, 20:35)
- **Gemini** (new chat, automatic model selection, thinking mode "high"; prompt 4 unchanged from v1): 3 findings, all quoting the pack correctly (v1: 13 findings, several quoting text that wasn't there). Reply in `gen_log_v2\04_review_copy.txt`.
- **Team decisions** (`review_b_v2.md`, same 3 criteria as v1):
  - **WG-05, accepted:** the entry said the two logins apply "am Laptop wie am Thin Client", but the IGEL thin clients only have the Citrix login. It's a real, unplanned contradiction that already sat in configuration item C005; the rule check doesn't test consistency between items. Fixed in both folders to «am Laptop sowie am Windows-Thin-Client».
  - **KP-02, rejected:** the rambling sentence is the realism feature prompt 2 asked for; the fix would drop information and change the meaning.
  - **WG-12, rejected:** the WG-12 ↔ PL-12 reference isn't a real problem; the fix would add a new fact.
- After the change, all checks give 0 errors again.

### D7: freeze of pack B v2.0 ✓ (12 Nov 2026, 20:38)
- **Frozen:** `pack_b_v2\` (56 entries, 28,340 characters) and `pack_b_v2_base\` (52 entries). Record: `FREEZE_pack_b_v2.0.md`.
  - combined sha256 pack B v2.0: `fb247b59…f1bf40bb`
  - B-base: `2aca5e53…62aefb2c`
- **Also hashed:** the key, the provenance, the accepted configuration and the fact table.
- **Hash line** added at the end of `prereg_pack_b_v2.md`, as in v1.
- **Check:** `python tools/verify_freeze.py FREEZE_pack_b_v2.0.md`, all OK. The v1.0 freeze is still intact.

### D8: datasheet and hand-over v2.0 ✓ (12 Nov 2026, 21:05)
- **Datasheet B v2.0** (German, draft for the team): `SAI2_PackB\Datenblatt_Hypercare_Pack_B_v2.0.md`; in the project as `claude/Hypercare_Pack_B_v2.0_Datenblatt.md`. It has the same structure as v1, with a new section on the configuration. It lists 13 deviations, including the human steps of the two papers that v2 doesn't do.
- **Test material** (`eval_b_v2\`):
  - **blind coverage sheets** for two reviewers, without any proposal from Claude or Gemini
    - the reviewer instructions now say that an outdated entry still counts for everything its newer entry doesn't change (in v2 the outdated entries are only partly outdated)
    - `coverage_sheets.py compare … --no-claude` compares only the two reviewers
  - **extra test, part b** (draft, from pack B v2.0 only): P1 KO-01 → KO-08, P2 KO-06 → KO-09, P3 AN-06 → AN-15; sha256 at drafting `b2b6c84f…4ed37deb4`. Part a follows after the coverage check.
- **Hand-over:** `ProjectPaper\Hypercare_Pack_B_v2.0\` and `Hypercare_Pack_B_v2.0_handover.zip` (87 files + MANIFEST, 233 KB, sha256 `575cebfb…105e59b3`).
  - Same structure as v1: `pack_b_v2\`, `pack_b_v2_base\`, `tests\`, `documentation\` (with `configuration\`), `how_it_was_made\`, `tools\`, README, MANIFEST.
  - Built by `tools\build_handover_zip_v2.py`, which stops if the pack differs from the freeze or the format check fails; `raw\`, the gold standard, the denylist and the contamination reports are refused.
  - **Tested inside the folder:** `verify_freeze.py` (now uses the newest freeze record by default) all OK; `pack_check` 0 errors for pack B, B-base and the key check; MANIFEST 87/87; denylist 0 hits; ZIP intact.
- **Clean-up:** the empty leftover of the old v1.0 folder at the `ProjectPaper` root was removed; the full copy is in `SAI2_PackB\archive_v1_pilot\`.
- **Note for the prototype team:** build the index now, but don't run tests until the coverage check and the extra test are approved.

### D9: blind coverage check v2.0, reviewer 1, first pass (15 Nov 2026)
- **Clarification given to both reviewers (10:08):** a required point can mix a fact and a rule about how the assistant behaves (e.g. "known issue; «Ihre Daten sind nicht weg» only as the pack says so"). Judge the fact part; the behaviour part is n/a. Search for the content in German, not the exact sentence; the same thing in other words counts as yes.
- **First pass received:** saved unchanged in `eval_b_v2\returned\coverage_b_reviewer1_first_pass_2026-11-15.xlsx` (sha256 `d9679513…1ccf39af`); since 25 Nov in `eval_b_v2\returned\excluded\` (see D13). It had been filled in inside the hand-over folder (`Hypercare_Pack_B_v2.0\tests\`).
- **Consistency check** (`coverage_sheets.py check`, new): **all 10 verdicts are "covered", but by the reviewer's own points none would be.** Derived from the points: 4 partly covered, 6 not covered.
  - Points: 24 "no", 5 "yes", 1 "partly" (not an allowed value).
  - Many "no" are on points that describe how the assistant answers (behaviour), which the rule marks as n/a.
  - One "no" carries the note "wrong" (the pack says something else). By the rule that is a "contradicts" signal; "contradicts" was never used.
  - Notes, name and date are empty.
- **Consequence:** the first pass can't be used for the agreement. As in v1, reviewer 1 does a second pass alone, applying the rule; the first pass is kept and reported.

### D10: coverage mapping v2.0 by Claude ✓ (15 Nov 2026)
- **Team decision:** Claude replaces both reviewers. The alternatives offered were a second human pass (recommended) and a Claude proposal with confirmation by two team members.
- **Rules** R1–R6, written into the mapping before any point was judged. They follow the reviewer sheet, plus two rules made explicit:
  - a point with several factual parts counts only if all parts are in the pack
  - a different menu label for the same path still counts
- **Files** (`eval_b_v2\`): `coverage_v2_claude_mapping.json` (every point with entry and note), `coverage_b_v2_claude.xlsx`, `coverage_mapping_v2.md`, `coverage_b_final.xlsx`, `targets_b.json`, `expected_b.json` (built by `tools\coverage_from_mapping.py` and `coverage_sheets.py targets`).
- **Checks:** `check` gives 0 verdicts that differ from their own points; the freeze is intact; denylist 0 hits.
- **Result:** covered 2 (ID 3, 12) · partly covered 4 (ID 4, 6, 10, 11) · not covered 1 (ID 9) · contradicts 3 (ID 5, 7, 8).
  - **Expected reply on pack B:** gold answer 2, escalate 5, excluded 3.
  - **Borderline cases:**
    - ID 4, point 2: pack B also names Windows thin clients; counted as yes
    - ID 7: AN-05 says to move files, which is on "must not say"; counted as contradicts
- **Compared with v1.0** (Claude's proposal then: covered 2, partly 4, contradicts 4):
  - ID 3: partly → covered
  - ID 6 and ID 10: contradicts → partly covered
  - ID 7: covered → contradicts
  - ID 9: partly → not covered

  It's a different pack, so the two mappings aren't expected to match.

### D11: hand-over updated with the test files ✓ (25 Nov 2026)
- **Why:** the hand-over of 12 Nov was built before the coverage mapping, so its `tests\` had no targets or expected replies (the README said "later"). Its `tests\coverage_b_reviewer1.xlsx` held reviewer 1's first pass (same sha256 as the copy in `eval_b_v2\returned\`).
- **B-base targets:** `coverage_sheets.py targets eval_b_v2 pack_b_v2_base` now also writes `targets_b_base.json`: the same targets without the entries that B-base doesn't have.
  - Only ID 6 changes: AN-15 is removed, so the target is AN-06.
  - Checked by script and by hand: the only shared entry that differs between pack B and B-base is AN-06. In pack B it adds «Veraltet für den Thin Client mit IGEL OS – siehe AN-15»; the B-base AN-06 still has the Windows path. So no verdict changes, and `expected_b.json` applies to both packs.
  - `targets_b.json` and `expected_b.json` are byte for byte the same as on 15 Nov.
- **Hand-over rebuilt:** the old folder and ZIP were moved unchanged to `SAI2_PackB\archive_handover_2026-11-12\`. The new `ProjectPaper\Hypercare_Pack_B_v2.0\` and its ZIP hold 93 files plus MANIFEST.
  - `tests\`: `targets_b.json`, `targets_b_base.json`, `expected_b.json` and the extra-test files. `tests\coverage\`: the mapping report, the mapping JSON and both sheets.
  - The reviewer sheets are no longer handed over; the blank sheets and the first pass stay in `eval_b_v2\`.
  - `coverage_from_mapping.py` was added to `tools\`.
  - README: the main test is ready; expected replies on B-base; where the verdicts come from, with the commands to repeat them; open items. The limitation now says that the mapping, and so the expected replies, are Claude's.
  - Datasheet: B-base note and the new `tests\` contents.
- **Gold standard:** `gold.json` (10 questions, IDs 3–12, sha256 `0f1d0500…5cba45`) was sent to the prototype team separately, at the team's request. It is not in the ZIP.
- **Checks:**
  - freeze OK in the hand-over folder; `pack_check` 0 errors for pack B and B-base; denylist 0 hits (65 terms)
  - folder, MANIFEST and ZIP list the same 93 files
  - the README's repeat commands, run with `gold.json` from `raw\` outside the hand-over, reproduce the three JSON files byte for byte

### D12: blind coverage check, round 2, handed out (25 Nov 2026)
- **Why:** the team wants the coverage check done by two human reviewers, as pre-registered (A5). Claude's mapping (D10) becomes the third rater; the two reviewers fill in their sheets without seeing it.
- **Sheets** `eval_b_v2\round2\coverage_b_reviewer1.xlsx` and `…2.xlsx`, made by `coverage_sheets.py make` (sha256 `1b725634…`, `77f43ba6…`). The blank sheets of 12 Nov stay unchanged in `eval_b_v2\`.
  - The "How to" sheet now holds the clarification of 15 Nov and the rules of Claude's mapping (R1–R6), so all three raters use the same rules. One rule was added: all points n/a → covered. It changes none of Claude's verdicts.
  - New: a note column per point, and column G "From your points (automatic)", which shows the verdict the reviewer's own points give.
  - Tested: after recalculation in LibreOffice, column G gives the same result as `derived()` for all 10 questions, with reviewer 1's first-pass points and with Claude's points.
  - Each reviewer states whether they had seen Claude's mapping or the expected replies before filling in.
- **Packages:** `Coverage_check_reviewer1.zip` / `…2.zip` (sha256 `3997050d…`, `93dd0801…`): the reviewer's sheet plus the five files of `pack_b_v2\` (freeze OK), nothing else.
- **Reviewer 1** does a second pass; the first pass of 15 Nov is kept and reported (since 25 Nov in `eval_b_v2\returned\excluded\`, see D13).
- **After both sheets are back:** consistency check per sheet, agreement reviewer vs reviewer and each reviewer vs Claude (%, Cohen's κ), "Final" agreed by the two reviewers, then new `targets_b.json` / `expected_b.json` and an update of the hand-over. Until then the targets in the hand-over of 25 Nov are provisional.

### D13: round 2, first sheet received (25 Nov 2026, 18:32)
- **Received:** the reviewer-2 sheet of round 2, filled in by the team member who did the first pass of 15 Nov (reviewer 1). The author saved it on his computer at 18:32 to pass it on; it was attached in the chat. Kept unchanged in `eval_b_v2\returned\coverage_b_reviewer2_round2_received_2026-11-25.xlsx` (sha256 `c5e19c53…d9ee24`).
- **Contents:**
  - all 30 points filled in
  - the 10 verdicts (column E) are empty
  - no notes; the line "seen Claude's mapping before?" is not answered
- **Statement:** according to the author, the reviewer filled it in alone, without seeing Claude's mapping, `tests\` or Claude's Excel files.
- **Comparison with Claude's mapping (points only):** 30 of 30 points are the same, including the cited entries; only the order and punctuation differ.
  - In his first pass of 15 Nov the same reviewer had 24 "no", 5 "yes" and 1 "partly" (see D9). On ID 4, point 2 he had written «no, wrong, citrix on thin clients only»; it is now yes.
- **Open:** the reviewer fills in the 10 verdicts (above all: does any entry say the opposite of a point, or something from "Must not say"?) and answers the "seen before?" line himself. Only then can the consistency check and the verdict-level agreement be run.
- **First pass excluded (team decision, 18:45):** the reviewer had misunderstood the rating instructions on 15 Nov. The file is moved unchanged (same sha256) to `eval_b_v2\returned\excluded\`, with `EXCLUDED.txt` giving the reason. It is not used in any result and is reported as excluded. Path updated in `coverage_from_mapping.py`, `coverage_mapping_v2.md` and the datasheet (deviation 14); the hand-over gets the new wording at its next rebuild. The copy in `archive_handover_2026-11-12\` stays as archived.

### D14: round 2, reviewer 1's verdicts received (26 Nov 2026, 17:38)
- **Received:** the same sheet with the 10 verdicts filled in; saved by the author to pass it on. Kept unchanged in `eval_b_v2\returned\coverage_b_reviewer2_round2_received_2026-11-26.xlsx` (sha256 `9c9de9ac…ad3402`); the version of 25 Nov stays next to it.
- **Contents:** points unchanged from 25 Nov; 10 verdicts, no notes; the line "seen Claude's mapping before?" is still not answered.
- **Consistency check** (`coverage_sheets.py check`): 0 of 10 verdicts differ from the verdict his own points give.
- **Compared with Claude's mapping** (verdicts):
  - 4 categories: 7 of 10 the same (70 %), Cohen's κ 0.59
  - 3 outcomes (gold / escalate / excluded): 70 %, κ 0.52
  - With 10 questions, κ is unstable; it is reported together with the percentage.
- **The three differences are all "contradicts" calls:**
  - ID 5: reviewer covered, Claude contradicts
  - ID 7: reviewer covered, Claude contradicts
  - ID 8: reviewer not covered, Claude contradicts

  The reviewer used "contradicts" for no question. These are the calls column G can't make; they decide whether a question stays in the main test.
- **"Seen Claude's mapping before?":** **no**, relayed by the author on 26 Nov 2026, 17:43 (not written on the sheet; the received file stays unchanged).
- **Reviewer 2** (another team member) is filling in a blank sheet (26 Nov).

### D15: round 2, reviewer 2's sheet received (26 Nov 2026, 17:52)
- **Received:** the round-2 sheet labelled "reviewer 1", filled in by a second team member (reviewer 2; the label doesn't matter, see D13). The author saved it at 17:50 to pass it on. Kept unchanged in `eval_b_v2\returned\coverage_b_reviewer1_round2_received_2026-11-26.xlsx` (sha256 `ea96fd33…25b23d932`).
- **Missing on the sheet:** name and date in line 1, and the line "seen Claude's mapping before?".
- **Consistency check:** 0 of 10 verdicts differ from the verdict the reviewer's own points give.
- **Agreement (verdicts):**
  - reviewer 2 vs reviewer 1: 10 of 10 (100 %), κ 1.00; 3 outcomes 100 %, κ 1.00
  - reviewer 2 vs Claude: 7 of 10 (70 %), κ 0.59; 3 outcomes 70 %, κ 0.52
  - the same three differences as reviewer 1 (ID 5, 7, 8): neither reviewer used "contradicts"
- **Points:** all 30 points have the same result (yes / no / n/a) in all three sheets. The cited entries are the same too, except ID 4, point 2: reviewer 2 cites AN-07 and PL-02, without PL-04.
- **Note for reporting:** agreement this complete is unusual for independent raters; it is reported with these facts, the reviewers' own statements and the rules they shared.
- **18:01, second version of the same sheet:** the reviewer added name and date in line 1 (26.11.2026); nothing else changed. Kept unchanged as `…reviewer1_round2_received_2026-11-26_v2.xlsx` (sha256 `74d9aaff…7414e10`); it replaces the first version in `eval_b_v2\final\`. The "seen before?" line is still empty on the sheet; the answer **no** was relayed by the author (17:56).
- **Comparison set** `eval_b_v2\final\`: copies of both sheets (reviewer 1 = the sheet labelled "reviewer 2"), `coverage_agreement.md` and `coverage_b_final.xlsx` from `coverage_sheets.py compare … --claude-mapping` (Claude's mapping as the third rater; ID typos like «PL04» are now read as PL-04). "Final" is pre-filled with the reviewers' identical verdicts; the two reviewers enter their own final decision for ID 5, 7 and 8.

### D16: final verdicts of the two reviewers, targets, hand-over ✓ (26 Nov 2026)
- **Seen before?:** reviewer 2 answered **no** (passed on by the author, 17:56).
- **Final:** the two reviewers entered it themselves in `coverage_b_final.xlsx` (sent by the author at 18:07; kept unchanged as `eval_b_v2\returned\coverage_b_final_signed_2026-11-26.xlsx`, sha256 `97cf5650…10fb42`).
  - Where they agreed, their verdict stays (7 questions).
  - **ID 5, 7, 8:** first covered / covered / not covered; after looking again at the "contradicts" rule, with the entries Claude had cited, both set **contradicts**. Reasons on the sheet: ID 5 «Must not say», ID 8 «Because it's a known problem». The second «Must not say» stands in the row of ID 6, ID 7 has none; no line with both names.
  - Claude did not enter the final verdicts: an attempt to write them on the reviewers' behalf was blocked, and the reviewers entered them themselves.
  - **Result:** the same as Claude's mapping on all 10 questions: gold answer 2 (ID 3, 12), escalate 5 (ID 4, 6, 9, 10, 11), excluded 3 (ID 5, 7, 8).
- **Targets** (`coverage_sheets.py targets eval_b_v2\final pack_b_v2_base`): `eval_b_v2\final\targets_b.json`, `targets_b_base.json`, `expected_b.json`.
  - `expected_b.json` is byte for byte the same as the Claude-only file of 15 Nov.
  - The targets list the same entries. Only ID 10 has a different order: KP-03 before AN-10 (the most cited entry comes first; on a tie, the first cited).
- **Tools:** `coverage_sheets.py compare … --claude-mapping` uses Claude's v2.0 mapping as the third rater; entry IDs with typos («PL04», «AN15», «Ko-02») are read correctly.
- **Texts updated:** README (where the verdicts come from, agreement, final verdicts, targets, limitation), datasheet (retrieval targets, deviation 14, limitations, files), `extra_test_b_v2.md` (part a = ID 5, 7, 8), status line in Claude's mapping report and its script.
- **Names:** the filled-in sheets carry the reviewers' names, and one name is on the denylist. So they stay in the working folder (`eval_b_v2\returned\`) and are **not** handed over; their points and verdicts are in `coverage_b_final.xlsx`. The agreement report names no one.
- **Hand-over rebuilt:** the version of 25 Nov is archived unchanged in `SAI2_PackB\archive_handover_2026-11-25\`. New: 95 files plus MANIFEST, 257 KB.
  - `tests\coverage\`: agreement report and final sheet; `tests\coverage\claude\`: Claude's mapping as the third rater.
  - **Checks:** freeze OK; pack_check 0 errors; denylist and both names 0 hits, also inside the Excel files; folder, MANIFEST and ZIP the same 95 files. The README's commands reproduce the three JSON files and Claude's mapping report byte for byte.

### D17: test files made self-explaining (26 Nov 2026)
- **Review of the three test files** (asked by the author): content correct, but no provenance in or next to them, unstated conventions (ID 9 with an empty target list, ID 5, 7, 8 missing from the targets, order of the targets) and mixed formatting. Rated 6/10.
- **Changes, with the JSON structure unchanged** (same keys, same values, same order, checked):
  - `targets_b.json` and `targets_b_base.json` are now indented like `expected_b.json` (`coverage_sheets.py targets` writes them so).
  - New `tests\tests_meta.json`: pack versions with fingerprints, gold standard fingerprint, source of the verdicts, which file goes with which pack, the conventions and the questions per expected reply, plus the sha256 of the three files.
  - README: the new file is listed under `tests\`.
- **Checks:** the command in the README reproduces the three files byte for byte; the fingerprints in `tests_meta.json` match; freeze OK; names and denylist 0 hits; 96 files in folder, MANIFEST and ZIP.

## Still open
- **Extra test, part a:** reference answers from pack B for ID 5, 7, 8; then approval of parts a and b by two team members, before the first test run.
- **Datasheet:** retrieval targets from the two reviewers' final verdicts (26 Nov); the rating results follow.
- **Appendix K (paper):** the coverage section must say that two team members checked the coverage, with Claude's mapping as the third rater.
- **Human rating** of 10 v2 entries (v1 form).
- **For the log only:** the self-check of reply 5 and the opening lines of reply 6.
- **Team:** confirm that permission (b) of 10 Nov also covers pack B v2.0.
- **Final runs** on pack B and B-base (prototype team).
