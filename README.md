# Floorwalker – GenAI Hypercare Assistant

Floorwalker answers staff questions in the weeks after an IT go-live in a Swiss
care organisation. It answers only from the go-live's Hypercare Pack, names
the entries it used, and hands a question over to the project team instead of
guessing. It is the MVP of a group project in the module SAI1 "AI Applications
in Industry" (BFH, autumn semester 2026), by Angela Seckler, Silvio Spahr,
Micha Streit and Julien Widmer.

The deployed MVP is at **https://floorwalker.widmerwebsites.ch** (the project
team gives out the password). Start with [`sai1/README.md`](sai1/README.md):
quick start, settings, architecture, evaluation, deployment, Docker and known
issues.

| Folder | Content |
|---|---|
| [`sai1/`](sai1/) | The app: Python and FastAPI for search and answers, a React page in `frontend/`, tests, evaluation, the Dockerfile. [`SPEC.md`](sai1/SPEC.md) holds its rules and decisions, [`MAP.md`](sai1/MAP.md) what is built |
| [`Hypercare_Pack_B_v2.0/`](Hypercare_Pack_B_v2.0/) | The synthetic Hypercare Pack B v2.0, Floorwalker's knowledge base, with its documentation and tests. Frozen on 12 November 2026; the app reads it in place and never changes it |

## What is not here

This repository was set up on 11 December 2026 from the team's private working
repository (commit `ecc16b6`), which keeps the full history. Two kinds of files
of the pack's `how_it_was_made/inputs/` were left out, although its
`MANIFEST.txt` still lists them:

- `change_description.md`, the IT partner's description of the change, which
  is under a confidentiality clause;
- the six interview transcripts (`E01.txt`–`E04.txt`, `S01.txt`, `S02.txt`).
  They are anonymised, but the interviews were not given for publication.

Neither is read by the app, its tests or the pack's freeze check
(`tools/verify_freeze.py`). The gold standard of the evaluation (`gold.json`)
is not here either; see [Evaluation](sai1/README.md#evaluation).

## Origin

The RAG base comes from the SAI3 project (Building AI Applications, BFH,
spring 2026) by Julien Widmer and Yannic Doutaz: document loading, chunking,
hybrid retrieval with reranking, LLM backends and PII masking. Pack B and the
interviews behind it come from the module SAI2 (Innovation through Generative
AI), by Spahr, Widmer, Piller and Zeiter. Much of the code and of the
documentation was written with Claude Code; the report's AI statement and
SPEC §11 say which decisions the team took.
