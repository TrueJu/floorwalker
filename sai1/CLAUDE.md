# Working on Floorwalker (sai1/)

## The spec comes first
1. Change [SPEC.md](SPEC.md) first: the rule, and a build slice with Given/When/Then.
2. Then the code, then the tests in `tests/test_s<N>_….py` for that slice.
3. Record a team decision in SPEC §11, only if the team took it.
Mechanical changes (typos, renames) skip step 1.

## Keep the map up to date
When a box of [MAP.md](MAP.md) changes status, update it in the same commit.

## Running it
```bash
pip install -r requirements-dev.txt         # or: uv pip sync requirements-dev.txt
python -m rag.build_index                   # --rebuild after a pack change
python app.py                               # http://localhost:7860
python -m pytest                            # no key, no network
python -m ruff check .                      # lint (ruff.toml)
cd frontend && pnpm install && pnpm build   # after a change in frontend/src/; commit dist/ too
```

## House rules
- Never edit `../Hypercare_Pack_B_v2.0/`: the pack is frozen. A changed pack is a new version.
- Only `nutzerseitig` entries may reach the model or the user; keep both visibility checks (`rag/nodes.py`, `rag/context.py`).
- Limits belong in code, not only in the prompt: sources are checked in `rag/reply.py`.
- No question or answer text in logs; no secrets in the repository (`.env` stays local).
- The assistant never gives care, medical or medication advice; such questions appear only as out-of-scope cases.
- Prompt examples never come from the gold standard or from pack B; evaluation cases never come from the prompt examples.
- Never put evaluation results in the repository that were not run.
- Pin dependencies: change `requirements.in`, regenerate the three lock files with the commands at its top, commit all of them.
- Models are pinned to a Hugging Face commit (`rag/config.py`); change the name and the revision together.
- English only (British spelling) in code, interface and docs.

## Git
Work on a branch and open a pull request into `main`; CI must pass. The
deployed MVP is run from `main`, so never push to it directly.
