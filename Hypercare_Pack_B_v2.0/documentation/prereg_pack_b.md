# Pre-registration pack B

**Date:** 9 Nov 2026 · written before the first prompt · plan v3.8, part B2

## Models
- **Generation (prompts 1–3):** Claude Fable 5.1, in the claude.ai chat. One new chat outside the SAI2 project; memory, references to past chats, web search and personal preferences switched off; default settings. The exact time and settings go into `gen_log/00_setup.md`.
- **Review (prompt 4):** a model from the Gemini family (Google), in a new chat with default settings. The exact model version goes into `gen_log/04_review.md`.
- This deviates from plan v3.8, which rules out a Claude model for writing. It was a team decision, and the paper reports it.

## Inputs (frozen before prompt 1)
- The model gets only `to_fable/01_prompt_plan.txt`, which embeds the four inputs, plus prompts 2 and 3. sha256 values: `to_fable/manifest.txt`.
- **Fact table:** 67 rows (change description 23, interviews 38, team 6); 6 known issues with timelines from `make_timelines.py --seed 42`.
- **Not in the input:** X01–X03, the gold standard, pack A, datasheet A, the paper drafts.

## Sense check of prompt 1 (fixed in advance)
- The reply is the text in `to_fable/01b_sense_check_reply.txt`, word for word: values not in the fact table are invented by the model and marked «simuliert».
- The team accepts the proposed «simuliert» facts unchanged. It rejects only those that contradict the fact table or the change description, or that contain real names or personal data, and logs every rejection in `gen_log/01_plan.md`.

## Scoring after the freeze
- covered → gold standard unchanged
- missing or only partly there → expected answer type "escalate"
- contradicts the gold standard → question excluded from the pack-B comparison and reported

## Rules for the generation
- **Imperfections:** exactly 3 outdated entries (each with a superseding entry) and 1 near-duplicate pair.
- **Attribute targets:** length about 1/3 very short, 1/2 medium, 1/6 long; ±10 points tolerance.
- **Re-run rule:** at most one per prompt, only for broken format or rules, logged.
- **Freeze:** pack B is frozen before coverage is checked and never patched afterwards.

## Hash after the freeze
Frozen 10 Nov 2026 as pack B v1.0. Combined sha256 of `pack_b/*`: `02f5f2e234d3969ea3ca2290b16e1dad7dbf6c53b2aa4d15fd8ebbd8e3d82ddb` (per-file values and B-base in `FREEZE_pack_b_v1.0.md`). This prereg file had sha256 `b312adaf…cace28` before this line was filled in.
