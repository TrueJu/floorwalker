# Floorwalker on the lecture map

The SAI1 deployment lecture ends with a map of every part of a production
system; the lecturer's BikeShop example puts itself on that map. This page
does the same for Floorwalker: which boxes the MVP has, where they are, and
which it leaves out. What is missing is what the report lists as still to build
(chapter 7, "From MVP to product").

✅ in Floorwalker · 🟡 partly · ⬜ not in Floorwalker

| Box | Floorwalker | Where |
|---|---|---|
| **User, browser** | ✅ Two roles: users ask; the project team reads the handed-over issues. | [SPEC §3](SPEC.md), [app.py](app.py) |
| **DNS, server, HTTPS** | 🟡 The published image runs on a virtual server of its own (Infomaniak, Switzerland) at `floorwalker.widmerwebsites.ch`, behind Cloudflare and Caddy. DNS, the server and the proxy are set up in the operator's infrastructure repository, not here; an example for Caddy is in the README. | [README: Deployment](README.md#deployment), [SPEC §9.1](SPEC.md) |
| **Frontend** | ✅ A web page (React, Tailwind CSS, built with Vite), laid out for a phone first: a sign-in card when the server asks for a password, an Ask tab with a home view (welcome, example questions, the chats of this browser tab, the first-use instructions one tap away) and the chats themselves, an AI notice under the question box, sources under each answer that open the entry's text, thumbs up/down and a hand-over button; a Project team tab. | [frontend/](frontend/), [SPEC §9.2](SPEC.md) |
| ↳ legal pages | ⬜ No privacy page or terms. | — |
| ↳ help | 🟡 First-use instructions on the page only. | [ui.ts](frontend/src/content/ui.ts) |
| ↳ product analytics | 🟡 Answer log (reply type, sources, prompt version, model, time) and thumbs up/down, without text; no dashboard. | [rag/pipeline.py](rag/pipeline.py), [app.py](app.py) |
| **API** | ✅ JSON endpoints between the page and the Python code: sign-in, ask, hand-over, the team's list, ratings, and a health check. Made for the page only; no API for other systems. | [app.py](app.py), [SPEC §9.2](SPEC.md) |
| ↳ sign-in, roles | 🟡 No accounts: one shared password opens the page (`RAG_ACCESS_PASSWORD`, then a signed cookie for 30 days), a second one the team's list (`RAG_TEAM_PASSWORD`). | [app.py](app.py), [SPEC §9.2](SPEC.md) |
| ↳ rate limit | 🟡 Up to four questions at a time; no limit per user and none on password attempts in the app. A rate limit at the edge and a spend limit on the API key are the operator's job; the deployed MVP is behind the Cloudflare rules of its zone and has a key of its own with a spend limit. | [app.py](app.py), [README: Run with Docker](README.md#run-with-docker) |
| ↳ shield | 🟡 The prompt treats the question as data; the code accepts only sources that were in the context and never shows model text for out-of-scope questions. No guard against prompt injection before the model call. | [rag/reply.py](rag/reply.py), [prompts/](prompts/) |
| **Backend** | ✅ Pack reading, visibility filter, hybrid search and reranking, reply check, hand-over. **This is the use case.** HyDE (a draft answer for the search by meaning) is built as a switch: measured on 5 Dec 2026 without a gain, so off by default. | [rag/](rag/), [rag/hyde.py](rag/hyde.py), [SPEC §6](SPEC.md) |
| **Database** | 🟡 A search index (ChromaDB, built from the pack into the image) and JSON Lines files for issues and logs; no database. | [rag/build_index.py](rag/build_index.py), [rag/handover.py](rag/handover.py) |
| ↳ schema · migrations | ⬜ Not needed: the index is rebuilt from the pack. | — |
| **Backups** | ⬜ None for `data/` (issues, logs). On the deployed server it lives in the container, so a new image starts with an empty list. | [SPEC §9.1](SPEC.md) |
| **Queue, worker, scheduler** | ⬜ Not needed: one answer per request. | — |
| **LLM provider** | ✅ Claude Opus 5.5 via the Anthropic API by default, with a set and logged thinking effort; a local open-weight model or OpenAI can be chosen. With HyDE on, a second, small Claude model (Haiku 5.5) writes the search draft. | [rag/llm.py](rag/llm.py), [rag/hyde.py](rag/hyde.py), [SPEC §6](SPEC.md) |
| **Email / ticket system** | ⬜ The hand-over is stored in a file; nothing is sent. | [rag/handover.py](rag/handover.py) |
| **SSO provider** | ⬜ None. | — |
| **Logs · metrics** | 🟡 Answer and feedback logs without text; no metrics endpoint. | [rag/pipeline.py](rag/pipeline.py) |
| **Monitoring → alert** | 🟡 The container has a health check (`/api/health`) and restarts when the app ends. For the deployed MVP the operator's monitoring checks the address from outside and alerts the operator; that is not in this repository. | [compose.yaml](compose.yaml), [README: Deployment](README.md#deployment) |
| **nDSG / GDPR frame** | 🟡 No personal data in the pack or the logs; only user-facing entries reach the model; optional masking of questions. Questions go to Anthropic by default; issues hold what users typed. | [SPEC §5 R7, R10](SPEC.md) |
| **Spec + CLAUDE.md** | ✅ The spec is the contract; CLAUDE.md holds the working rules. | [SPEC.md](SPEC.md), [CLAUDE.md](CLAUDE.md) |
| **Git** | ✅ This repository; CLAUDE.md asks for branches and pull requests. | [CLAUDE.md](CLAUDE.md) |
| **CI (tests)** | ✅ Tests per build slice, lint, pack freeze and format checks on every pull request; a second job builds the page and checks that the committed build matches it, a third builds the container image, checks it (health on port 3000, search without network) and, on `main`, publishes it. | [tests/](tests/), [sai1.yml](../.github/workflows/sai1.yml) |
| **Deploy, staging, production, rollback** | 🟡 CI publishes every commit on `main` as an image, `ghcr.io/trueju/floorwalker:sha-<commit>` (CPU only, pinned versions, model and index inside, no secret). The server runs the tag the operator names and changes it by hand. No staging, no automatic deploy; rollback is the earlier tag. A compose file and the commands for a server of one's own are in the README. | [Dockerfile](Dockerfile), [compose.yaml](compose.yaml), [README: Run with Docker](README.md#run-with-docker) |
| **Secrets** | ✅ `.env` is gitignored; `.env.example` lists every setting with its default and no secret value. | [.env.example](.env.example) |
| *(not on the map)* **evaluation** | 🟡 The commands for report Table 3 (results) and for retrieval (plain and with HyDE) exist and are tested, and so does an LLM judge (SAI2's) that fills in the rating sheets, not yet validated against human labels; runs on 5 Dec 2026 and, with the deployed settings, on 13 Dec 2026 in `results/`, without question and answer texts. | [rag/eval/](rag/eval/), [results/](results/), [SPEC §8](SPEC.md) |
