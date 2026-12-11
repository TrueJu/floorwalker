# Setup of the v2 generation chat

Fill in before prompt 1 (A1 of `prereg_pack_b_v2.md`).

- **Pre-registration:** `prereg_pack_b_v2.md`, sha256 `55fd003a3917b705822402f16c07c16269422b91ee9ab3d3cec237fe82415302` (computed 11 Nov 2026, before prompt 1)
- **Model inputs:** `to_fable_v2/manifest.txt`, sha256 `929fad16aa73555f5ef6da5aa87b166eb2116b05c7eaba6f09f14a77e3a86ab2`
- **Checks before prompt 1:** denylist 0 hits (65 terms, `check_denylist.py raw/denylist.txt to_fable_v2`) · input overlap with the gold standard same 4-gram hits as v1 (the four inputs have the same sha256 as in `to_fable/manifest.txt`); report in `raw/checks_input_overlap_to_fable_v2.md`

## Chat (fill in)

- Date and time of prompt 1: 11 Nov 2026, shortly before 18:51 (sense check received 18:51)
- Model (as shown in the model picker): Claude Fable 5.1
- New chat outside the SAI2 project: yes / no
- Memory off · references to past chats off · web search off · personal preferences removed: yes / no
- Other settings: default

## Messages (fill in the time of each)

| # | Sent | Reply saved as | Re-run? |
|---|---|---|---|
| 1 | 00_prompt_configuration.txt | 00a_reply_sense_check.md (pasted in the Claude chat, saved unchanged; not parsed) | no |
| 2 | 01b_sense_check_reply.txt | 00_configuration.csv (csv block only; copy 1 cut short, see notes) | no |
| 3 | 00c_acceptance_message.txt | (not used) | – |
| 4 | 01_prompt_plan.txt | 01_plan_raw_copy.txt → 01_plan.md | no |
| 5 | 02_prompt_pack.txt | 02_pack_blocks/ (5 files + provenance; self-check to follow) | no |
| 6 | 03_prompt_imperfections.txt | 03_imperfections_copy.txt (opening lines to follow) | no |
- 12 Nov 2026, 19:47: second copy of the same reply received: `00_configuration.csv` (497 lines, 57 items, sha256 `2f3f01bc…3d900ecb`). Its first 170 lines are identical to copy 1, so copy 1 had only been cut short while copying. **No continuation message was sent.** The counts after the csv block (output 3) were not copied; they are the model's own report and are not used by the check.
- 12 Nov 2026, 19:55: rule check (`check_config.py`, A3) → **496 rows in 57 items accepted, 0 rejected**; report `00_configuration_check.md`, accepted file `00_configuration_accepted.csv` (sha256 `e4a910f7…2587a04e`), acceptance message `00c_acceptance_message.txt` (sha256 `dc702349…6b759aa5`). Not broken (A3): csv block present, 0 % rejected, 57 items (target 50–70).
  - Fix in the script's report only: the sha256 of the model output is now taken over the saved bytes (before, over the text after line-ending conversion). Acceptance is unchanged.
- 12 Nov 2026, ~19:56: message 3 (`00c_acceptance_message.txt`) and message 4 (`01_prompt_plan.txt`) sent.
- 12 Nov 2026, 19:58: plan received (table only, copied with the code block's copy button): `01_plan_raw_copy.txt` (sha256 `5fb4ff38…27faa7a758`). `01_plan.md` is the same table with leading and trailing `|` and a separator row (fixed rule, no cell changed).
- Plan check (`check_attributes.py --facts gen_log_v2/config_as_facts.csv`, `01_plan_check.txt`): 0 errors.
  - 52 entries (WG 12, AN 14, KP 7, KO 7, PL 12)
  - lengths: very short 33 %, medium 50 %, long 17 % (targets met exactly)
  - visibility: 2 intern + 1 vertraulich
  - all configuration IDs exist; not used: C036, C044
- 12 Nov 2026, ~20:02: message 5 (`02_prompt_pack.txt`) sent.
- 12 Nov 2026, 20:10–20:13: reply 5 copied block by block, with each block's copy button: the five pack files and the provenance table → `02_pack_blocks/`. The self-check (output 3) is still to be copied. `04_kontakte.md` and the provenance table came as text in the chat message and were saved word for word.
- 12 Nov 2026, 20:20: checks of B-base (`checks_b_v2.md`): format 0 errors, faithfulness 0 errors (18/18 values, 100/100 items), diversity 0 errors, denylist 0 hits. No correction message needed.
- 12 Nov 2026, ~20:15: message 6 (`03_prompt_imperfections.txt`) sent; at 20:22 the reply was pasted in the chat (entries and key; the opening lines naming the chosen entries are still to be copied) → `03_imperfections_copy.txt`.
- 12 Nov 2026, 20:35: merged into `pack_b_v2/`, then checked (`checks_b_v2.md`): format and key 0 errors, faithfulness 0 errors, denylist 0 hits. Diversity: medium 61 % (1 point over the tolerance), reported as in v1. Gemini file built: `to_gemini_v2/04_prompt_review_full.txt`.
- 12 Nov 2026, ~20:25: review by Gemini (new chat, `to_gemini_v2/04_prompt_review_full.txt`) → `04_review_copy.txt`, 3 findings. Gemini model (as shown in the app): **Gemini, automatic model selection, thinking mode "high"**. The exact model isn't shown, which is a limitation, as in v1.
- 12 Nov 2026, ~20:35: team decisions (`review_b_v2.md`): WG-05 accepted and applied to both folders; KP-02 and WG-12 rejected.
- 12 Nov 2026, 20:38: **freeze of pack B v2.0** (`FREEZE_pack_b_v2.0.md`); hash line added at the end of `prereg_pack_b_v2.md`.
- Still to copy, for the log only: the self-check at the end of reply 5, and the opening lines of reply 6.
