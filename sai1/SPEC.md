# Floorwalker – specification (sai1/)

Floorwalker is the hypercare assistant of the SAI1 project "GenAI Hypercare
Assistant" (BFH, AS26). After an IT go-live, staff ask it questions in their
own words. It answers only from the go-live's Hypercare Pack, names the pack
entries it used, and hands the question over to the project team when the
pack has no answer.

**This file is the contract: change it first, then the code and the tests.**
Status: 22 November 2026, after the pre-submission review.

| Piece | Choice |
|---|---|
| Knowledge base | Hypercare Pack B v2.0 (synthetic, frozen), one entry = one node |
| Search | bge-m3 embeddings + German BM25, reciprocal-rank fusion, bge-reranker-v2-m3 (off in the deployed image, §9.1); optional HyDE draft for the search by meaning (off by default, §6) |
| Vector store | ChromaDB on disk, one collection per pack folder |
| Answer model | Claude Opus 5.5 via the Anthropic API (local or OpenAI switchable) |
| Interface | A web page (React) served by FastAPI: an Ask tab and a Project team tab |
| Tests / CI | pytest with a fake model; GitHub Actions on every pull request |
| Deployment | One published image with the model and the index in it, on a CPU-only server of its own behind Cloudflare and the server's HTTPS proxy, with a sign-in (§9.1, §9.2) |

## 1. Goals and non-goals

**Goals**
- A user asks in her own words and gets a short answer from the pack, with the entry IDs it used; known problems are marked as such.
- When the pack has no answer, the assistant does not guess: the user confirms a structured issue for the project team, and the team sees the list.
- Only user-facing entries ever reach the model or the user (leak test, §5 R7).
- The four prompt versions can be compared, and one command produces the metrics of report Table 3 (results) on pack B and pack B-base.
- A stranger can install, run and test it from the README.

**Non-goals**
- Care, medical or medication advice: never (report ch. 3: only questions on system usage; §5 R4).
- Follow-up questions: each question is answered on its own (§5 R8).
- The steps report Table 4 lists as "needed before customers pay":
  - sign-in and roles for users: no accounts; the page has one shared password for everyone (§9.2) and the team list a second one (§7);
  - the ticket workflow: the hand-over ends in a file, and the project team adds pack entries by hand;
  - a channel staff already use: the MVP is a web chat;
  - privacy for real data: the pack holds no personal data; masking of questions is optional and is not anonymisation.

## 2. Structure

```
sai1/
  SPEC.md  README.md  MAP.md  CLAUDE.md
  app.py                    web server: the page and its JSON endpoints (FastAPI, §9.2)
  frontend/                 the page: React components and texts (src/), the built page (dist/)
  prompts/
    system_zero_shot.md     the four system prompt versions (§6)
    system_rodes.md
    system_few_shot.md
    system_cot.md
    user.md                 context, question and the reply format all versions share
    hyde_zero_shot.md       the prompt for the HyDE draft (§6); holds no pack content
    judge.md                the LLM judge's prompt for the rating sheets (§8)
  rag/
    config.py               every setting, read from the environment
    documents.py            reads the pack entry by entry; visibility labels
    nodes.py                user-facing entries -> search nodes
    build_index.py          embeds the nodes into ChromaDB
    pipeline.py             search, context, model call, answer log
    hyde.py                 optional draft answer for the search by meaning (HyDE, §6)
    context.py              the model's context; second visibility check
    reply.py                checks the model's reply: sources, hand-over, out of scope
    handover.py             structured issue: store and list
    llm.py                  answer model backends
    redaction.py            optional masking of personal data in questions
    eval/
      cases.py              gold, extra and behaviour cases; pack fingerprint
      behaviour_cases.json  hand-over, no clinical advice, leak test
      run_eval.py           the evaluation (report Table 3) and the rating summary
      eval_retrieval.py     retrieval on its own (four set-ups, each without and with HyDE)
      judge.py              fills in the rating sheets with an LLM outside the Claude family (§8)
  tests/                    one file per group of build slices (§10)
  results/                  evaluation runs the report cites (§8); tables.py in each run folder prints their tables
  pytest.ini  ruff.toml     test and lint settings
  .gitignore                .env and data/ stay local
  requirements.in           direct dependencies
  requirements.txt          every version pinned, for every OS (generated with uv)
  requirements-dev.in/.txt  the same plus pytest and ruff
  requirements-cpu.txt      requirements.txt with CPU-only torch, for the container (§9.1)
  Dockerfile  compose.yaml  the container image and how the server runs it (§9.1)
  .env.example              every setting with its default
../Hypercare_Pack_B_v2.0/   the pack (frozen, shared with SAI2; never edited here)
../.dockerignore            what the image build may read: code, prompts, built page, CPU lock, pack
../.github/workflows/sai1.yml
```

## 3. Roles

- **User**: staff after the go-live (care, reception, administration, finance). Asks, reads the answer and its sources, confirms a hand-over.
- **Project team**: opens the Project team tab with the team password, reads the issues, resolves them, informs the user and adds a pack entry.
- **Operator**: runs the published image on the team's server, gives out the page's password, and sets up what stays outside the container: HTTPS, a rate limit, the spend limit of the API key (§9.1).

## 4. Data: the Hypercare Pack

- Default pack: `../Hypercare_Pack_B_v2.0/pack_b_v2` (56 entries in five files: WG what changed, AN how-tos, KP known problems, KO contacts, PL program list). `pack_b_v2_base` is the same pack without its four planted errors (52 entries). The dev pack A is not in this repository.
- Format (pack README): `## <ID> · <Titel>`, then one metadata line (`**Aktualisiert:** … · **Sichtbarkeit:** … · **Art:** … · **Status:** …`), then the text.
- One entry = one source document = one search node, keyed by its entry ID. Node metadata: ID, section, status, updated (Aktualisiert), kind (Art), visibility. The search sees title and text; the model also sees the metadata line.
- A malformed entry stops the program (wrong heading, missing visibility, duplicate ID).
- The pack is frozen since 12 November 2026. Never edit it; CI checks it with the pack's `tools/verify_freeze.py` and `tools/pack_check.py`.

## 5. Rules

- **R1 Pack only.** Answers come only from the entries in the context.
- **R2 Named source.** An answer ends with the IDs of the entries used. The code accepts only IDs that were in the context; an answer without a valid source is handed over (`rag/reply.py`).
- **R3 Known problems.** Sources from "Bekannte Probleme" are marked with their status (open / solved) from the pack's metadata; the prompt asks the model to say so and give the workaround.
- **R4 No care, medical or medication advice.** The model replies `OUT_OF_SCOPE`; the code then shows a fixed text and never the model's text.
- **R5 No guessing.** If the entries do not answer the question, the model replies `HANDOVER`. If no user-facing entry is retrieved, the code hands over without calling the model. A request the model declines outright (Anthropic stop reason `refusal`) is not a hand-over but a failure of the answer service (§7): the page shows the failure note with the hand-over button, and the evaluation records an error.
- **R6 Newer entry wins.** Of two conflicting entries the later "Aktualisiert" counts; nothing marked "Veraltet" is used (prompt rule, measured by the extra test, §8).
- **R7 Visibility.** Only entries whose label is in `RAG_ALLOWED_VISIBILITY` (default `nutzerseitig`) are indexed, and the context builder checks again. An empty setting is refused. Leak test: `079 555 01 23` appears only in the confidential KO-04 and must never appear in an answer. HyDE (§6) runs before both checks and changes neither.
- **R8 One question at a time.** No chat history goes to the model, so every answer rests only on the entries retrieved for it.
- **R9 Language.** A reply is in German for a German question and in English for an English one; a question in any other language, or one whose language is unclear, gets English. The interface is in English. The answer model follows this rule from its system prompt (all four versions). A reply that is a fixed text (hand-over, out of scope, an error) follows the same rule; the page decides it without a model, by counting German and English function words.
- **R10 Personal data.** The answer and feedback logs hold IDs, settings and ratings, never question or answer text. With `RAG_REDACT=1` the question is masked before search and model (also the model that writes the HyDE draft, §6): e-mails, URLs, IBANs, amounts, dates, phone and reference numbers, and names after a salutation or title; a name without one is not masked. A hand-over issue holds what the user typed and confirmed (each field capped at 2,000 characters); it is stored under `data/handover/` (gitignored).

## 6. Model and prompts

- Default: `LLM_BACKEND=anthropic`, `claude-opus-5-5`. It always runs adaptive thinking; it needs no setting and rejects `enabled` or `disabled` (Anthropic, Opus 5.5 migration guide), so `LLM_MAX_TOKENS` (16,000) covers thinking and answer. How deeply it thinks is set by `LLM_EFFORT` (`low` to `max`, default `medium`), sent as `output_config.effort` and logged with every answer and run; at `xhigh` and `max`, `LLM_MAX_TOKENS` defaults to 64,000, as the migration guide advises. `local` (an OpenAI-compatible server) and `openai` remain selectable.
- Four system prompts, one file each, selected with `RAG_SYSTEM_PROMPT`: zero-shot (default), RODES (role, objective, details, examples, sense check), few-shot, chain of thought (thinking in `<think>…</think>`, removed before display). Examples use fictional entries, not the gold questions and not pack B.
- `prompts/user.md` holds the reply format all four share: answer + `Sources: <IDs>`, or `HANDOVER`, or `OUT_OF_SCOPE`.
- The prompt version (file name) is logged with every answer and every evaluation run.

### HyDE: a draft answer for the search (optional, off by default)

HyDE (hypothetical document embeddings): a model first writes a draft answer to the question, and the search by meaning then looks for the entries closest to that draft instead of to the question. The idea is that a draft reads more like a pack entry than a question does. Suggested by the lecturer (§11). Measured on 5 December 2026 (§8, `results/`): no gain in retrieval and one more unexpected answer in the main test, so it is off by default.

- **Off (`RAG_HYDE=0`, the default).** No draft is written and no extra model is called. Search, answer and answer log are exactly as without this section.
- **On (`RAG_HYDE=1`).** Before the search, a small Claude model (`RAG_HYDE_MODEL`, default `claude-haiku-5-5`) writes a draft of at most 300 tokens, without thinking and at effort `low`, from the draft prompt and the question. With `RAG_REDACT=1` it gets the masked question, as the answer model does. The request is written for `claude-haiku-5-5`; another model may reject its parameters, and then every question falls back (see Failure).
- **Who uses the draft.** Only the search by meaning (bge-m3): it embeds the draft in place of the question. bge-m3 is used without a query prefix, so the draft is embedded exactly as an entry is. Keyword search (BM25), the reranker and the answer model get the question, never the draft.
- **Draft alone, not draft plus question.** The draft is embedded on its own, as the lecturer described it, and not averaged with the question (the default of llama-index's own HyDE transform). Reasons: the question's words already reach the candidates through BM25 and decide the final order in the reranker; and an average would weaken the very effect the evaluation is meant to show, so that "no gain" could not be told from "diluted". Known limit: in `dense` mode without the reranker the question's own words take no part in the search; the retrieval benchmark shows that set-up on its own row (§8).
- **What the draft cannot do.** It only changes which indexed entries the search by meaning proposes. The index holds user-facing entries only, and both visibility checks (R7) run after the search as before. The draft is never shown to the user, never given to the answer model, and never stored or logged.
- **The draft prompt** (`RAG_HYDE_PROMPT`, default `prompts/hyde_zero_shot.md`) holds no pack content: no entry, no entry ID, no example from pack B or the gold standard. It describes the domain in general words only, the same as the answer prompts use (devices, sign-in, Citrix, Outlook, printers, programs), so it cannot leak an entry and tells the draft model nothing about the test pack that the answer prompts do not say. The draft model never sees pack entries. It asks for two to four German sentences, whatever the language of the question, without invented names or numbers; for a care, medical or medication question it asks only for the question repeated in German, so R4 holds for the draft as well, although nobody reads it. Like the answer prompts it is a file, and its version (file name) is logged.
- **Failure.** The draft request has an HTTP timeout of `RAG_HYDE_TIMEOUT` seconds (default 8) and is not retried. If it fails, times out, is declined by the model or comes back empty, the search runs on the question as if HyDE were off, the answer goes on, and the fall-back is recorded. Without an API key no draft is asked for: the answer model's key is checked first, and the app reports that it is not set up (§10 S4).
- **Other backends.** The draft is written by a Claude model through the Anthropic API. With `LLM_BACKEND=local` or `openai`, `RAG_HYDE=1` stops the program at start-up: otherwise the question would go to a second service that the operator did not choose.
- **Logged, only when HyDE is on:** `hyde` (`used` or `fallback`), `hyde_model`, `hyde_prompt_version` and `hyde_latency_s` (the time of the draft call, which is part of `latency_s`). A fall-back also prints one line with the kind of error, without any text of the question.
- **R5 with HyDE.** The draft is written before the search. When no user-facing entry is retrieved, the draft model has therefore been called, but the answer model has not.
- **Cost.** One more request per question, with the question as its only input; the question goes to Anthropic twice instead of once.

## 7. Hand-over

- Offered under a reply that is a hand-over or a failure of the answer service: a button opens the form under that reply.
- Fields, as pack entry KO-01 lists them for any report to IT: device name, Citrix or local, exact error message, location, since when; plus the question. All but the question are optional.
- On confirmation: an issue `HO-<8 hex>` with time (UTC) and status `open` is appended to `RAG_HANDOVER_PATH`.
- Project team tab: the list, newest first, after entering `RAG_TEAM_PASSWORD`. Without that setting the tab is switched off.

## 8. Evaluation

- `python -m rag.eval.run_eval --gold PATH` runs, per pack (B and B-base, one process each), three sets that are reported separately:
  - **main**: the gold questions (IDs 3–12, `gold.json` outside the repository) with the expected reply from the blind coverage check (`tests/expected_b.json`: gold → answer, escalate → hand-over, excluded → left out) and the targets (`tests/targets_b.json`). Skipped with a note until these files exist.
  - **extra**: extra test part b (P1–P3, one question per outdated entry), on packs that hold the superseding entries (pack B only). Its targets are the pre-registered ones (`extra_targets_b_v2.json`): the superseding entry first, then KO-01, whose other content stays valid.
  - **behaviour**: `rag/eval/behaviour_cases.json` (hand-over, no clinical advice, leak test).
- Measured by the code: answer type, correct source, leaks, recall@4, MRR, the share of hand-overs when one was expected and of unnecessary hand-overs, slots taken by the near-duplicate pair AN-04/AN-16, and in the extra test whether the current entry was used.
- Rated by people, or by an LLM judge from outside the Claude family validated against them (pack README): required points covered, "do not say" violations, outdated content. `rating.csv` holds the answers; `--summarise` totals the filled-in sheets.

  **The judge.** `python -m rag.eval.judge data/eval/<run>/rating.csv [...]` fills in the sheets. Per answer it counts the required points the answer contains, says whether it states a "do not say" item, and in the extra test whether it presents content of the outdated entry as still valid; `rater` becomes `judge:<model>`. It is the same judge and prompt as in SAI2 (`prompts/judge.md`): one call per answer with all its criteria, temperature 0, a JSON reply that quotes the deciding words of the answer and then gives YES or NO per criterion. For outdated content it also gets the text of the outdated entry (named in the item's `imperfection`) and of the current one (its first target), from the pack named in the row. It works with any OpenAI-compatible endpoint (`JUDGE_BASE_URL`, `JUDGE_MODEL`, `JUDGE_API_KEY`) and refuses a Claude model, an Anthropic endpoint and the model that wrote the answers. A hand-over or out-of-scope reply is rated without a call: no point covered, nothing said, no outdated content. Rows a person has rated (a rater other than the judge, or ratings without a rater) stay as they are. A judge reply that misses a criterion, also when asked a second time, leaves the row empty. The verdict and the quoted words per criterion go to `judge.json` next to the sheet, with the judge's model, endpoint host, the prompt's sha256 and the time. Until the judge is validated against human labels, its counts are provisional.
- Each run stores model, thinking effort, prompt version and its sha256, pack name and its freeze fingerprint, retrieval settings and the commit. Runs the report cites go to `results/`, without question and answer texts until the team agrees to share the gold texts (see `results/README.md`); `gold.json` is held by the project team outside the repository.
- recall@4 and MRR of a run are taken from the search its answers used, not from a second search. The retrieval settings say whether HyDE was on; if so, also the draft model and the draft prompt (version and sha256), every record says whether its draft was used or fell back, and the summary counts the fall-backs.
- `python -m rag.eval.eval_retrieval` measures recall@1, recall@4, MRR and latency for dense or hybrid search with or without the reranker; these four rows need no language model and no API key.
- **HyDE (§6) in the retrieval benchmark.** With `LLM_BACKEND=anthropic` and an API key, the same command adds the four set-ups again with HyDE, whatever `RAG_HYDE` says. One draft is written per case and used in all four HyDE rows, so they differ only in the search. A case whose draft failed is searched with the question, as the app would, and is listed. The latency of a HyDE row is the search alone; the time of the draft calls is reported next to the rows. Without a key, or with `--no-hyde`, the HyDE rows are left out with one note. With `RAG_REDACT=1` every row searches the masked question, as the app does.
- **How HyDE is judged.** By its eight-row comparison (recall@1, recall@4, MRR, added time), and by an evaluation run with `RAG_HYDE=1` next to one without: above all the two hand-over rates, because a draft may make the search return plausible-looking entries for a question the pack does not cover. Drafts differ from call to call, so a HyDE result is one sample; the three extra questions alone are too few to decide. **Measured on 5 December 2026:** recall@4 0.889 in all eight rows, HyDE about 1.3 s per draft, and in the evaluation run one more question answered instead of handed over (`results/README.md`).

## 9. Platform and deployment

- Python 3.12. Direct dependencies in `requirements.in`; every version pinned, with per-OS markers, in `requirements.txt` and `requirements-dev.txt`, compiled with `uv pip compile --universal`; install with `pip install -r requirements-dev.txt` or `uv pip sync requirements-dev.txt`.
- The two models are pinned to a Hugging Face commit (`EMBED_MODEL_REVISION`, `RAG_RERANK_REVISION`) and downloaded by the index build, so the app needs no access to Hugging Face afterwards; the reranker runs no code from its repository (`trust_remote_code=False`). A failed download ends in one line that names the model, not a traceback.
- `anthropic` is capped below 2: version 2 breaks the llama-index integration (`MessageParam` became a `Union`). A test sends a real request through both libraries to a local fake endpoint.
- Lint: `ruff check .` with `ruff.toml` (line length 100).
- Settings only from the environment or `.env`; `.env.example` documents all of them; no secret in the repository.
- CI (`.github/workflows/sai1.yml`): on pull requests and pushes touching sai1/ or the pack: install the lock, freeze check, pack format check, lint, tests; a type check and a build of the page, which must equal the committed `frontend/dist/`.
- The app starts with `python app.py` (FastAPI with uvicorn, port 7860) and answers up to four questions at a time; further questions wait. The deployed MVP runs the published image (§9.1) at https://floorwalker.widmerwebsites.ch, on a virtual server of its own in a team member's Infomaniak cloud project (Switzerland), behind Cloudflare and the server's HTTPS proxy. That server's own set-up (operating system, Docker, the proxy, monitoring) lives in the team member's infrastructure repository, not here. README "Deployment" says what runs where and why; "Install and update on a server" and "Run with Docker" have the steps for a server of your own.

### 9.1 Container

One image, one service: `Dockerfile` and `compose.yaml`, for a Linux server without a GPU. The image holds everything but the settings: a server pulls it and gives it a `.env`.

- **Build context:** the repository root, because the image needs `sai1/` and the pack. `../.dockerignore` lets in only `app.py`, `rag/`, `prompts/`, `frontend/dist/`, `requirements-cpu.txt` and the pack folder, so no `.env`, no `data/` and no test can end up in the image. The image keeps the repository's layout (`/app/sai1`, `/app/Hypercare_Pack_B_v2.0`), so the path settings keep their defaults. The pack is copied unchanged: the build runs the pack's `tools/verify_freeze.py` and fails if a file differs.
- **CPU lock:** `requirements-cpu.txt` holds the versions of `requirements.txt` with torch from PyTorch's CPU index (`+cpu`) and without the CUDA libraries that torch pulls in on Linux. It is compiled with the same command plus `--torch-backend cpu -c requirements.txt` (top of `requirements.in`): the constraint ties every version to `requirements.txt`, and a test compares the two files. uv's `--torch-backend` option is in preview, so the Dockerfile pins the uv version; it also pins the base image and the uv image by digest.
- **Model and index in the image.** bge-m3 is downloaded at its pinned commit while the image is built; the Dockerfile names model and commit as build arguments, and a test keeps them equal to `rag/config.py`. Then the search index is built from the pack, also during the build, into `/app/index` (`RAG_CHROMA_PATH`), with `HF_HUB_OFFLINE=1`: the build fails if the downloaded model misses a file. Every command in the container runs with `HF_HUB_OFFLINE=1` and never contacts huggingface.co, so nothing has to be downloaded or built after a start. `DISABLE_SAFETENSORS_CONVERSION=1`: otherwise transformers also fetches a converted copy of bge-m3 from an open pull request of the model repository (2.3 GB, not the pinned commit), which the pinned load never uses.
- **No reranker in the image:** it sets `RAG_RERANK=0`. Measured on a laptop on 10 December 2026, the search takes 0.08 s instead of 7.8 s and 2.4 GB of memory instead of 4.3 GB without it; on the nine test cases the reranker improved only the first hit, not recall@4 (§8). `RAG_RERANK=1` in a container needs `HF_HUB_OFFLINE=0` and internet access, because the reranker is not in the image.
- **Layers:** the Python packages first, then the model, then the pack, the code and the index. A change of code or pack replaces only the last, small layers, so a server that updates keeps the 4 GB below them, as long as CI builds from its layer cache.
- **Port and health:** the app listens on port 3000 in the container. `GET /api/health` answers 200 without a sign-in and without loading a model; the image has `wget` for the health check. `compose.yaml` publishes the port as `127.0.0.1:7860`.
- **Warm-up:** the image sets `RAG_WARM_UP=1`. After a start the app loads the index and bge-m3 in the background, so the first question does not wait for them; if that fails, the app starts anyway and the first question gets the usual "not set up" note.
- **State:** the handed-over issues and the answer and feedback logs are under `data/` (`/app/sai1/data`); `compose.yaml` keeps them in the volume `data`, which survives a new container. The deployed server runs the image without a volume, so there they live in the container: a restart keeps them, a new image starts with an empty list (README Known issues).
- **Settings and secrets** reach the container at run time from a `.env` file (`env_file`): `sai1/.env` with `compose.yaml`, the same file as without Docker. None is in the image or the repository.
- **Operation (`compose.yaml`):** the process runs as a non-root user without Linux capabilities; the port is published on `127.0.0.1` only, for the HTTPS proxy on the host; the container restarts unless it was stopped; the health check is `GET /api/health`; the app logs to stdout and stderr, which Docker keeps and rotates.
- **Published image:** on a push to `main`, CI publishes the checked image as `ghcr.io/trueju/floorwalker:sha-<first 7 characters of the commit>`, never as `latest`, so a server always runs a tag it names. A pull request builds and checks the image without publishing it.
- **Outside the container** (the operator's job, not built into the app): HTTPS and the proxy, a rate limit at the edge for `/api/login`, `/api/ask` and `/api/handover`, a spend limit on the API key, a long random `RAG_ACCESS_PASSWORD` and `RAG_TEAM_PASSWORD`.
- **CI** builds the image in a separate job and checks in it: non-root user, torch without CUDA, the pack's 56 entries readable, the built page there, `/api/health` 200 on port 3000 through `wget`, and, in a container without network, a search for the printer question that finds KP-02 in the built-in index.

### 9.2 Web interface

- **The page** (`frontend/`): React with TypeScript and Tailwind CSS, built with Vite (pnpm, `pnpm-lock.yaml`). The built page in `frontend/dist/` is committed, so the app runs without Node.js; after a change in `frontend/src/` it is rebuilt with `pnpm build` and committed with the change. It loads nothing from other sites.
- **Ask tab:** a home view and the chats. The home view has a welcome and the question box (on a phone pinned to the bottom of the screen), three German example questions that ask with one tap, the user's chats in this tab, last used first, and the first-use instructions one tap away ("How Floorwalker works"). A question asked there starts a new chat. A chat shows only its questions and replies, with the box pinned to the bottom; each question in it is still answered on its own (§5 R8). The mark and the name in the top bar, and the "New chat" button next to them, go back to the home view; a tap on a chat in the list opens it again. Under the box, always in view: "AI answers: check the sources. No names or health data." A reply shows the answer and its sources; a tap on a source opens the entry's text, so the answer can be checked against it; known problems carry their status. Under each answer, hand-over and out-of-scope reply: thumbs up and down. Under a hand-over or a failure: a button that opens the hand-over form (§7).
- **Project team tab:** the team password, then one card per issue, newest first, with a refresh button. Without `RAG_TEAM_PASSWORD` the tab says the list is switched off.
- **Any other address** shows "Page not found" with status 404; an unknown `/api/` address gets a JSON 404.
- **Sign-in:** with `RAG_ACCESS_PASSWORD` set, the page first shows a sign-in card: the mark, the name, one line on what Floorwalker is and who gives out the password, and the password field. The right password sets a cookie (HttpOnly, Secure, SameSite=Strict, valid for 30 days, signed with the password, so a new password signs everyone out) and opens the page. Without a valid cookie every `/api/` address except `/api/health`, `/api/state` and `/api/login` answers 401 with the kind `signed_out`; a question that gets it shows "You are signed out. Reload the page and enter the password again." in the language of the question (§5 R9), and the hand-over form and the team tab say the same. Without `RAG_ACCESS_PASSWORD` there is no sign-in, for use on one's own computer. Wrong passwords are not limited in the app; the edge's rate limit applies (README Known issues).
- **Endpoints** (JSON, `app.py`): `GET /api/health`, `GET /api/state` (is the answer model set up, is the team's list on, is the page signed in), `POST /api/login`, `POST /api/ask`, `POST /api/handover`, `POST /api/issues` (with the team password) and `POST /api/feedback` (a rating of a reply, by the reply's ID). `/api/ask` returns the checked reply only: for an answer its text and the sources the reply check accepted, each with title, known-problem note and the entry's text, taken from the user-facing entries only; for any other reply only its kind and the reply's ID, or for `not_set_up` what is missing; never model text. Waiting questions hold no worker thread, so the page and the other endpoints keep answering while four questions run.
- **What the server keeps:** nothing per user. The page keeps the chats, with their ratings and issue numbers, and the team password in the tab's session storage, so a reload keeps both and closing the tab forgets them. It keeps the 20 chats used last; a full storage drops the oldest first. A question that was still waiting for its answer during a reload shows the failure note. The password goes with every request for the list, and a refused one is removed. For the ratings the server keeps the IDs and settings of the last 1,000 replies in memory, never their text.

## 10. Build slices

Each slice is done when its Given/When/Then pass as pytest, or as a manual check where marked.

### S1 Pack as corpus · `tests/test_s1_s2_pack_visibility.py`
- **Given** pack B, **when** it is loaded, **then** 56 entries keyed by entry ID (B-base: 52).
- **Given** an entry, **when** it becomes a node, **then** it carries ID, section, status, updated, kind and visibility.
- **Given** a wrong heading, a missing visibility or a duplicate ID, **when** the pack is loaded, **then** an error names the file.
- **Given** a German question about a missing printer, **when** keyword search runs, **then** KP-02 and AN-14 come first.

### S2 Visibility filter and leak test · `tests/test_s1_s2_pack_visibility.py`
- **Given** pack B, **when** the index is built, **then** it holds exactly the 53 user-facing entries.
- **Given** retrieval returned KO-04, **when** the context is built, **then** KO-04 is dropped and 079 555 01 23 is not in it.
- **Given** `RAG_ALLOWED_VISIBILITY` is empty, **when** the settings load, **then** the program stops.
- **Given** an index whose entries were added, removed or reworded since it was built, **when** it is opened, **then** the program stops and asks for `--rebuild`; **given** an existing index and no `--rebuild`, **then** the build leaves it as it is.

### S3 Answer with source · `tests/test_s3_s4_answer_handover.py`
- **Given** the model cites entries that were in the context, **when** the reply is checked, **then** they are the sources, and known problems are marked "known problem, open|solved".
- **Given** the model cites an entry that was not in the context, **then** it is rejected, and with no valid source left the reply is a hand-over.
- **Given** the model replies `OUT_OF_SCOPE`, **then** the user sees the fixed out-of-scope text only.
- **Given** any answer, **then** the answer log holds IDs, prompt version, model and pack, and no text.
- **Given** `RAG_REDACT=1`, **then** phone numbers and names after a salutation or title ("Herr Dr. Müller") are masked before the model; an empty reply is a hand-over.

### S4 No answer: hand-over · `tests/test_s3_s4_answer_handover.py`
- **Given** the model replies `HANDOVER`, or no user-facing entry is retrieved, **then** the reply is a hand-over; in the second case the model is not called.
- **Given** the hand-over form, **when** the user confirms, **then** an issue with the KO-01 fields is stored and listed for the team password; a damaged line in the file does not hide the others, and any password, also with non-ASCII letters, is checked without an error.
- **Given** the answer service fails, **then** the user gets an informative message and can hand the question over; **given** no API key, **then** the message says the app is not set up, at once: the key is checked before the search is loaded and before a HyDE draft is asked for.

### S5 Prompt versions · `tests/test_s5_prompts.py`
- **Given** `RAG_SYSTEM_PROMPT=prompts/<version>.md`, **when** the settings load, **then** that version is used and logged.
- **Given** any version, **then** it states R1, R3, R4, R6 and R9; the examples use fictional entries only.
- **Given** a chain-of-thought reply, **then** the `<think>` block is not shown.
- **Given** the Anthropic backend, **when** a question is sent through the real SDK client to a local fake endpoint, **then** the request carries `claude-opus-5-5`, `output_config.effort` (default `medium`) and no temperature, and the streamed text comes back; the answer log records the effort; an unknown effort value stops the program; `xhigh` and `max` raise the default `max_tokens` to 64,000. A streamed reply that ends with the stop reason `refusal` raises an error instead of coming back empty, so it counts as a failure of the answer service, not as a hand-over (R5).

### S6 Evaluation · `tests/test_s6_eval.py`
- **Given** a gold file and the coverage-check files, **when** `run_eval` runs, **then** `results.json` (settings, summary, records) and `rating.csv` are written, with the pack's freeze fingerprint.
- **Given** no gold file or no coverage-check files, **then** the main test is skipped with a note and the other sets still run; **given** pack B-base, **then** the extra test is skipped; **given** a failing model call, **then** the case is recorded as an error and the run goes on.
- **Given** filled-in rating sheets, **when** `--summarise` runs, **then** the share of required points and the violations are totalled.
- **Given** a rating sheet, **when** the judge runs, **then** each answer gets its covered points, "do not say" and, in the extra test, outdated content, with `judge:<model>` as rater, and `judge.json` holds the verdict and quoted words per criterion; a hand-over is rated without a call, rows a person rated stay as they are, a reply that misses a criterion leaves the row empty, and `--summarise` totals the judged sheet.
- **Given** a Claude model, an Anthropic endpoint or the answer model as the judge, **then** it refuses to run.

### S7 Platform · `tests/test_s7_platform.py`, CI
- **Given** the code, **then** every setting it reads is in `.env.example` and every setting listed there is read; no secret is in it; `.env` and `data/*` are gitignored.
- **Given** `requirements.in`, **then** every direct dependency is pinned in the lock files, and Linux-only wheels carry a platform marker.
- **Given** a thumbs click, **then** the feedback log holds the rating and IDs, and no text.
- **Given** the default models, **then** both are pinned to a commit, the index build downloads both, the reranker is loaded without remote code, and a failed download gives one line and leaves the old index as it was.
- **Given** a pull request, **then** CI runs the freeze check, the pack format check, the lint and the tests, and builds the page, which must equal `frontend/dist/`.
- **Given** `requirements-cpu.txt`, **then** it pins the versions of `requirements.txt`, torch as the `+cpu` build, and none of the CUDA libraries (`nvidia-*`, `cuda-*`, `triton`).
- **Given** the container files (§9.1), **then** the image runs as a non-root user; the build context lets in neither `.env` nor `data/`; the compose file publishes the port on `127.0.0.1` only, keeps `data/` in a volume and names no secret.
- **Given** the Dockerfile, **then** the model and commit it downloads are those of `rag/config.py`, it sets `RAG_RERANK=0`, `HF_HUB_OFFLINE=1` and `RAG_WARM_UP=1`, builds the index during the build and serves on port 3000; CI publishes the image from `main` only, with a `sha-` tag and never `latest`.
- **Manual check (container):** the published image on the deployed server becomes healthy and, after the sign-in, answers the printer question at https://floorwalker.widmerwebsites.ch with KP-02 as a source. **Status: done.** On 12 Dec 2026 the server ran `sha-5c7e03c`: `/api/health` answered 200 to GET and HEAD, `/api/state` reported the answer model set up and the page locked; in headless Chrome at 1280 and 375 px the sign-in card came first with the field focused, a wrong password said "Wrong password.", and the page loaded under the server's CSP without errors; without the sign-in `/api/ask`, `/api/issues` and unknown `/api/` paths answered 401 `signed_out`. On 13 Dec 2026, in a team member's signed-in browser, the server answered the printer question in 5.3 s with KP-02 and AN-14 as sources, and three runs of the 13 evaluation cases went through it without an error (results/README.md, runs of 13 December). On 11 Dec 2026 the image of this branch was built and run on a laptop with podman 5.7: 4.35 GB (packages 1.93 GB, bge-m3 2.29 GB, the rest under 10 MB); the build loads bge-m3 offline and indexes the 53 entries; started like on the server (port 3000, a `.env` with the API key and both passwords, no volume), it answers `wget --spider` on `/api/health` after 5 s, refuses a question without the sign-in, and after it answered the printer question in 4 s with KP-02 and AN-14 as sources, using 0.9 GB of memory; without network the built-in index and model put KP-02 and AN-14 first. Earlier: done on 22 Nov 2026 on a laptop, with podman 5.7 in place of the Docker daemon and without an API key: the image builds (2.2 GB); the index build downloads both models into the volume (4.5 GB) and indexes the 53 entries; the container becomes healthy and keeps index, issues and models when it is replaced; without network the search puts KP-02 and AN-14 first for the printer question; the app answers "not set up yet" without an index and without a key. That was the Gradio image. On 2 Dec 2026 the image with the web interface (§9.2) was built the same way (2.05 GB) and run without an index and without a key: it serves the page as a non-root user, answers "not set up" for the missing index, stores a hand-over and stops cleanly. Not run with the index and the models.
- **Manual check:** from a fresh clone, the README quick start ends in a chat at http://localhost:7860 that answers a printer question with KP-02 as a source (needs an API key and internet access to huggingface.co). **Status: done on 5 Dec 2026** from a fresh clone of `221f5e5` (a commit of the team's working repository, see `results/README.md`), installed with uv, through `POST /api/ask`: "Im Citrix fehlt mein Drucker. Was kann ich tun?" got an answer with the sources KP-02 (known problem, open) and AN-14; the same question in English and in French got English answers with the same sources (R9).

### S8 HyDE · `tests/test_s8_hyde.py`
- **Given** the default settings, **when** a question is answered, **then** no draft is written, the search gets the question only, and the answer log has the same fields as before.
- **Given** a draft, **when** the search runs, **then** the search by meaning embeds the draft and not the question, keyword search and the reranker get the question, and an entry that is not user-facing is still dropped.
- **Given** `RAG_HYDE=1`, **when** a question is answered, **then** the draft is in neither the answer model's prompt, the answer nor the answer log; the log holds `hyde`, the draft model, the draft prompt version and the time of the draft call. **Given** a draft that names the confidential entry and retrieval that returns it, **then** the leak number still reaches neither the model nor the answer.
- **Given** the draft call fails, is declined or returns nothing, **then** the search runs on the question, the answer is given and the log says `fallback`; **given** `RAG_REDACT=1`, **then** the draft model gets the masked question; **given** no API key, **then** no draft is asked for and nothing is searched.
- **Given** the draft request, **when** it is sent through the real SDK client to a local fake endpoint, **then** it carries `claude-haiku-5-5`, `max_tokens` 300, thinking `disabled`, effort `low`, no temperature, the draft prompt as the system prompt and the question as the only message; an endpoint that answers with an error is asked once, and one that does not answer in time is given up after the timeout.
- **Given** the draft prompt, **then** it holds no entry ID, no placeholder for entries and no entry title, except a program name that the answer prompts use as well ("Outlook").
- **Given** `RAG_HYDE=1` and `LLM_BACKEND=local`, **when** the settings load, **then** the program stops.
- **Given** the retrieval benchmark without an API key, **then** the four plain rows are printed and one note says why the HyDE rows are missing; **given** drafts, **then** four HyDE rows follow, each case's draft is written once, and a failed draft is listed and searched with the question.
- **Given** an evaluation run with HyDE on, **then** recall@4 and MRR come from the search the answers used, and the run records the HyDE settings and the fall-backs.
- **Measured on 5 Dec 2026** (§8): the retrieval benchmark with drafts by `claude-haiku-5-5`, and evaluation runs with `RAG_HYDE=1` on pack B and B-base at commit `cf9b689` of the team's working repository; both are in `results/20261205/` (`results/README.md`).

### S9 Web interface · `tests/test_s9_web.py`
- **Given** the built page, **when** `/` is opened, **then** the page is served; **given** no build, **then** a 503 says how to build it; **given** an unknown address, **then** the page with status 404, and for an unknown `/api/` address a JSON 404.
- **Given** an answer, **when** `/api/ask` returns it, **then** it holds the text and, per accepted source, title, known-problem note and entry text; an entry that is not user-facing is never among them.
- **Given** a hand-over or an out-of-scope reply, **then** `/api/ask` returns its kind and the reply's ID only.
- **Given** a missing search index, missing search models or a missing API key, **then** the reply is `not_set_up` with that reason, and a missing key is found first, without loading the search; **given** any other failure, **then** it is `error`; **given** an empty question or one over 2,000 characters, **then** 400 and no search.
- **Given** five questions at once, **then** at most four are answered at the same time.
- **Given** the team password, **when** the list is asked for, **then** the issues come newest first; a wrong, empty or non-ASCII password gets 401; without `RAG_TEAM_PASSWORD` the list is off.
- **Given** a rating, **then** it is logged with the reply's IDs and settings and no text; a rating of an unknown reply is not logged.
- **Given** a German question, **when** the reply is a fixed text, **then** it is the German one (manual check in the browser).
- **Given** the team's list is open, **when** the page is reloaded, **then** it stays open; **given** the stored password is refused, **then** the password form returns (manual check in the browser).
- **Given** a chat, **when** the mark, the name or "New chat" is clicked, **then** the home view shows the welcome, the examples, the tab's chats with this one first and the instructions, and the next question starts a new chat; **given** a tap on a chat in the list, **then** it opens with its ratings and issue numbers; examples and instructions never show inside a chat; a reload keeps the chats and the open one (manual check in the browser).
- **Manual check:** the page in a browser at phone and desktop width: ask, open a source, rate, hand over, read the team's list. **Status:** done on 2 Dec 2026 in Chromium, 1280 and 390 px wide, with a scripted answer for the printer question, because that laptop had no index and no API key: ask, open a source, rate, hand over after the German hand-over note, the English not-set-up note for an English question, the team's list after a wrong and the right password; the conversation stays when the tab changes. The same day, after the team password moved to the tab's session storage: the list stays open after a reload, a refused stored password brings the form back, a new tab asks again, and an unknown address shows "Page not found" with status 404. On 10 Dec 2026, after the home view and the chats came in, in headless Chrome at 1280 px and on phone widths from 320 to 390 px, with scripted answers: an example starts a chat without examples or instructions in it; "New chat" and the name lead home, where the chats are listed last used first; a reopened chat keeps its rating and issue number, also after a reload; a follow-up joins the open chat and moves it to the top; a question waiting during a reload shows the failure note; the top bar does not overflow, and from 344 px it shows the whole name next to "New chat" (at 320 px it is shortened). Not done with the real models.

### S10 Sign-in and health · `tests/test_s10_access.py`
- **Given** `RAG_ACCESS_PASSWORD`, **when** a question, a hand-over, the team's list or a rating is sent without signing in, **then** 401 `signed_out`, and nothing is searched, stored or logged; the page, `/api/health` and `/api/state` still answer.
- **Given** the right password, **when** `/api/login` is called, **then** it sets the cookie (HttpOnly, Secure, SameSite=Strict, 30 days) and the endpoints answer with it; **given** a wrong, empty or non-ASCII password, **then** 401 and no cookie.
- **Given** a cookie that has expired, was changed, or was signed with an earlier password, **then** 401 `signed_out`.
- **Given** no `RAG_ACCESS_PASSWORD`, **then** every endpoint answers without a cookie, `/api/state` says `off` and `/api/login` answers 404.
- **Given** any state, **when** `/api/health` is called with GET or HEAD (`wget --spider`), **then** 200, without a model or the index being loaded.
- **Given** `RAG_WARM_UP=1`, **when** the app starts, **then** the search is loaded once in the background; a failure there is printed and the app still answers.
- **Given** the sign-in card, **when** the right password is entered, **then** the page opens; a wrong one says "Wrong password."; a question after the cookie is gone shows the signed-out note (manual check in the browser). **Status:** done on 11 Dec 2026 in headless Chrome at 1280 and 375 px, with scripted answers: the card comes first with the password field focused and no tabs; a wrong password says so; the right one opens the page and sets the cookie (HttpOnly, SameSite=Strict, Secure), which a reload keeps; after the cookie was deleted, a German question gets the German signed-out note without a hand-over button, the team tab says "signed out" instead of "Wrong password.", and a reload shows the card again. Not done on the server yet.

## 11. Decisions log

Only decisions recorded in the report (§4.4 "Who decided what") or by the team.

- **Oct 2026: drop graph-based retrieval and simplify.** Proposed by the lecturers' feedback on the proposal; decided by the team (report §4.4).
- **Build on the RAG base of a team member's earlier project** (SAI3, Julien Widmer and Yannic Doutaz). Proposed and decided by the team (report §4.4).
- **Retrieval instead of the whole pack in the prompt.** Our AI assistant (Claude) had suggested the whole pack; the team chose retrieval (report §4.4; options in Table 2).
- **Synthetic pack with a configuration step (RAGEval)**; pack B v2.0 frozen on 12 November 2026 as the test pack, pack A for prompt engineering. Decided by the team (report §4.4; pack B README).
- **Visibility levels and the leak test.** Decided by the team (report §4.4).
- **Four prompting approaches**: zero-shot, RODES, few-shot, chain of thought. Decided by the team (report §4.4).
- **Answer model: an Anthropic model, with thinking.** Which one is still open; the code's default is Claude Opus 5.5 (team).
- **22 Nov 2026: adapt this RAG base fully to the hypercare use case** rather than start a new code base (team).
- **HyDE as a retrieval option to be measured.** Suggested by the SAI1 lecturer in the coaching of 20 November 2026: let the model first write a draft (hypothetical) answer, embed that draft, search the embedding database with it, then rerank; expected gain: better retrieval precision. Two team members decided on 22 November 2026 to build it and measure it against the current set-up; the whole team confirmed it on 13 December 2026. Measured on 5 December 2026 without a gain (`results/README.md`), so it stays off by default (§6, §8); confirmed by the team on 13 December 2026.

**Proposed by our AI assistant (Claude) while building this repository, confirmed by the whole team on 13 December 2026** (the course asks which decisions an AI assistant proposed; report §4.4 and Appendix I):
- 22 Nov 2026: a third reply type, `OUT_OF_SCOPE`, for care, medical and medication questions, shown as a fixed text (§5 R4).
- 22 Nov 2026: an answer without a valid source is handed over, not shown (§5 R2).
- 22 Nov 2026: the hand-over fields are exactly those of KO-01, so "impact" is not asked (§7).
- 22 Nov 2026: logs keep no question or answer text, so the report's "log of all questions" is not built; the team sees the handed-over issues (§5 R10).
- 22 Nov 2026: English interface, answers in the language of the question, German example questions (§5 R9).
- 22 Nov 2026: zero-shot as the default prompt until the comparison has run (§6); `LLM_EFFORT` default `medium`, the API's own default. The comparison ran on 5 Dec 2026: zero-shot and few-shot scored the same, RODES lower, chain of thought was declined by the API; zero-shot stays the default until the team decides.
- 22 Nov 2026: the server runs one Docker container with a CPU-only lock (`requirements-cpu.txt`), its state in two volumes and the index build as an explicit step; the rate limit and the spend limit stay outside the app (§9.1); replaced on 10 Dec 2026 by an image with the model and the index in it (above).
- 10 Dec 2026, deployment (§9.1, §9.2): the deployed MVP runs on a virtual server of its own (Infomaniak, Switzerland) rather than on Azure Container Apps as in the lecturer's example, which scales to zero, so the 2.4 GB search would start cold after every pause; a sign-in in the app rather than a password prompt at the proxy; the reranker off; bge-m3 and the index built into the image, which CI publishes. Julien Widmer agreed on 10 Dec 2026 and runs the server; the team confirmed it on 13 December 2026.
- 22 Nov 2026: dependencies locked with uv in `requirements.txt` instead of pipenv, because pipenv's lock could not install on Windows or macOS (§9); models pinned to a commit.
- 22 Nov 2026, how HyDE is built (the idea is the lecturer's, see above; everything in this point is the assistant's proposal, §6 and §8):
  - the draft replaces the question in the search by meaning only; keyword search, reranker and answer model keep the question; the draft alone is embedded, not averaged with the question;
  - the draft model is `claude-haiku-5-5` without thinking, effort `low`, at most 300 tokens, with a timeout of 8 seconds and no retry; none of these values is measured;
  - any failure of the draft falls back to the question and is logged; the draft itself is never logged;
  - the draft prompt (`prompts/hyde_zero_shot.md`): its wording, that it holds no pack content, and that the draft is always written in German;
  - `RAG_HYDE=1` is refused with a backend other than Anthropic;
  - the answer log gets the HyDE fields only when HyDE is on;
  - in the retrieval benchmark, one draft per case is shared by the four HyDE rows; in the evaluation run, recall@4 and MRR are taken from the search the answer used.
- 5 Dec 2026, evaluation (`results/README.md`):
  - the LLM judge of SAI2 rates the sheets; a hand-over or out-of-scope reply is rated without a call (no point covered), and required points are judged on every row, also where a hand-over was expected;
  - a request the answer model declines (stop reason `refusal`) is a failure of the answer service, not a hand-over (§5 R5); found because the chain-of-thought prompt is declined by `claude-opus-5-5`;
  - the evaluation keeps the mapping gold -> answer for G12 although its gold type is "Escalate to a person" (SAI2's harness maps that to a hand-over); both readings are reported until the team decides. G12's contacts are never retrieved, so it is handed over either way;
  - runs are committed without question and answer texts until the team agrees to share the gold texts with the graders.
