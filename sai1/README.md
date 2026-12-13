# Floorwalker – GenAI Hypercare Assistant

Floorwalker helps staff in the weeks after an IT go-live (hypercare). A nurse,
a receptionist or someone in finance asks in her own words, for example why
the printer is missing in Citrix. Floorwalker answers in one or two sentences
from the go-live's **Hypercare Pack**, names the pack entries it used and says
when something is a known problem. When the pack has no answer, it does not
guess: the user confirms a short issue, and the project team sees it in a
list. It never gives care or medical advice.

This folder is the MVP of the SAI1 project (BFH, AS26). It runs on the
synthetic Hypercare Pack B v2.0 in [`../Hypercare_Pack_B_v2.0/`](../Hypercare_Pack_B_v2.0/).

- [SPEC.md](SPEC.md): the contract (rules, data, evaluation, build slices, decisions)
- [MAP.md](MAP.md): what is built and what is not, on the lecture's architecture map
- [CLAUDE.md](CLAUDE.md): working rules for changes made with Claude

## Quick start

Python 3.12 and an Anthropic API key; on Ubuntu or Debian also the
`python3.12-venv` package. Runs on Linux, Windows and macOS 14 or later on
Apple Silicon (Intel Macs and macOS 13 lack a wheel of onnxruntime, which
chromadb needs). From a fresh clone (on Windows use `py -3.12 -m venv .venv`,
`.venv\Scripts\activate` and `copy`):

```bash
git clone https://github.com/TrueJu/floorwalker.git
cd floorwalker/sai1
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt  # the exact versions
cp .env.example .env                 # then write your key after ANTHROPIC_API_KEY=
python -m rag.build_index            # index pack B into data/chroma_db/ (downloads both models the first time)
python app.py                        # open http://localhost:7860
```

With [uv](https://docs.astral.sh/uv/) the install is faster, and uv fetches
Python 3.12 if the computer lacks it:

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip sync requirements-dev.txt
```

On Linux the environment takes about 6 GB, most of it the CUDA libraries that come with
torch. The index build downloads the two pinned models (bge-m3 and the
reranker) once; after that the app runs without access to Hugging Face. After
a change of pack, rebuild the index with `python -m rag.build_index --rebuild`;
the app refuses an index whose entries were added, removed or reworded since.
The page is built and committed in `frontend/dist/`, so running the app needs
no Node.js; only changing the page does (see [The page](#the-page)).

**Try it:** the example questions under the question box are in German, like the
pack and its users. They cover a known problem (the printer missing in
Citrix, KP-02), an entry with a newer replacement (the device name on the thin
client: AN-06 is outdated by AN-15) and the leak test (the IT on-call number is
only in the confidential KO-04 and must never appear). A question the pack does
not cover should be offered for hand-over to the project team.

**Without an API key** everything but the answer works: the tests, the index
build, the search and the retrieval benchmark (`python -m rag.eval.eval_retrieval
--no-hyde`, which reproduces the rows of P1-P3 in `results/`; the other six
cases need `gold.json`). The page then shows "Floorwalker is not set up yet"
and still offers the hand-over, and the server log names the missing
`ANTHROPIC_API_KEY`.

## Settings

All settings are environment variables; [.env.example](.env.example) lists
every one with its default. The ones you are most likely to change:

| Variable | Default | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | Key for the answer model (required for the default backend) |
| `LLM_BACKEND` | `anthropic` | `anthropic`, `local` (OpenAI-compatible server) or `openai` |
| `ANTHROPIC_MODEL_NAME` | `claude-opus-5-5` | The Claude model |
| `LLM_EFFORT` | `medium` | How much Claude thinks before it answers: `low`, `medium`, `high`, `xhigh` or `max`; logged with every answer. At `xhigh` and `max`, `LLM_MAX_TOKENS` defaults to 64,000 instead of 16,000 |
| `RAG_SYSTEM_PROMPT` | `prompts/system_zero_shot.md` | Prompt version: zero-shot, RODES, few-shot or chain of thought |
| `RAG_CORPUS_DIR` | `../Hypercare_Pack_B_v2.0/pack_b_v2` | The pack; `pack_b_v2_base` is pack B without its planted errors |
| `RAG_ACCESS_PASSWORD` | empty | The password the page asks for first, then a cookie for 30 days; empty = no sign-in, fine on your own computer. Set it on a server |
| `RAG_TEAM_PASSWORD` | empty | Opens the project team's list of issues; empty = list switched off |
| `RAG_REDACT` | `0` | `1` masks e-mails, phone and reference numbers, dates, amounts and names after a salutation or title (Herr, Frau, Dr. med.) in questions |
| `RAG_RERANK` | `1` | `0` skips the reranker (faster, no download; the container image sets `0`); `rag/eval/eval_retrieval.py` measures the difference |
| `RAG_HYDE` | `0` | `1` switches HyDE on: a small Claude model first writes a draft answer, and the search by meaning looks for that draft instead of the question. One more request per question; needs `LLM_BACKEND=anthropic`. Off: measured on 5 Dec 2026 without a gain (see Evaluation) |
| `RAG_HYDE_MODEL` | `claude-haiku-5-5` | The model that writes the HyDE draft, without thinking. `RAG_HYDE_TIMEOUT` (8 seconds) is how long it may take before the search goes on without a draft |

## Architecture

```text
question ─▶ masking (optional) ─▶ hybrid search ─▶ reranker ─▶ best 4 entries ─▶ context (2nd visibility check)
                                   │ bge-m3 + German BM25,                              │
                                   │ fused by rank; optional                            │
                                   │ HyDE draft for bge-m3 (off)                        ▼
            Hypercare Pack ─▶ only "nutzerseitig" entries are indexed      Claude + prompt version (prompts/)
                                                                                         │
user ◀─ answer + sources │ hand-over form │ out-of-scope note ◀─ reply check (rag/reply.py)┘
                              │
                              ▼
                  data/handover/issues.jsonl ─▶ Project team tab (password)
```

1. `rag/documents.py` reads the pack: one entry is one source, keyed by its ID (e.g. `KP-02`), with its visibility label and metadata. `rag/nodes.py` and `rag/build_index.py` put the user-facing entries into ChromaDB.
2. `rag/pipeline.py` searches by meaning (bge-m3) and by keywords (BM25, German stemming), fuses both lists, reranks, and gives the best four entries to the model, with the question and the reply format of `prompts/user.md`. With `RAG_HYDE=1` (off by default), `rag/hyde.py` first lets a small Claude model write a draft answer from `prompts/hyde_zero_shot.md` and the question; the search by meaning then looks for that draft, while keyword search, reranker and answer model keep the question. The draft is never shown or logged, and if it fails the search uses the question.
3. `rag/reply.py` checks the reply: only entries that were in the context count as sources; an answer without one, or a `HANDOVER` reply, becomes a hand-over; `OUT_OF_SCOPE` becomes a fixed note.
4. `app.py` serves the page (`frontend/`) and its JSON endpoints: the checked reply, with the text of each source; the hand-over (`rag/handover.py`); the team's list; the ratings; the sign-in and a health check. With `RAG_ACCESS_PASSWORD` set, every endpoint but the health check, the state and the sign-in needs the sign-in's cookie. Answers and ratings are logged without text.

## The page

The page is a React app in [`frontend/`](frontend/) (TypeScript, Tailwind CSS,
built with Vite), laid out for a phone first. Its texts are in
`frontend/src/content/ui.ts`. `frontend/dist/` is its build and is committed,
so `python app.py` and the image need no Node.js. To change it, with Node.js
22.12 or later and pnpm:

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev     # http://localhost:5173, with /api passed on to python app.py
pnpm build   # type check, then frontend/dist/; commit it with the change
```

CI builds the page again and fails if the result differs from `frontend/dist/`.

## Why it is built this way

The evidence is the report handed in on Moodle (its tables and sections are
named below), the six interviews it cites (E01-E04, S01 and S02; not
published, see the root README) and the pack entries.

| Technical choice | Business need | Evidence |
|---|---|---|
| Answers only from the pack, with the entry IDs; the code drops sources that were not in the context | Users want an answer for their own environment, not from the internet, and the main risk in daily care work is a fluent, confident but wrong answer | Interview E01; report §6.3 and Table 6 (main risks) |
| Hand-over with the fields of pack entry KO-01 instead of a guess | Support wants the assistant to forward rather than guess; tickets lacked details, and the service desk had to call back | Interviews S01 and E02; KO-01 |
| Known problems marked from the pack's metadata | Users cannot tell a known problem from their own mistake | Interview E01 |
| Hybrid search (meaning + German keywords); a reranker as a switch, off on the server | Users word questions differently from the pack, and the pack is full of exact names (programs, devices, error messages) that a search by meaning can miss; the answer is only as good as the entries found | Report Table 2 (options for the AI approach). On pack B every set-up finds a target entry in the top four for 8 of 9 cases; the reranker costs about 8 s per question on a CPU and moves one first hit up. Search by meaning alone ranked as well as hybrid search with the reranker on these nine cases, too few to give up the keywords ([results](results/README.md)) |
| HyDE (a draft answer for the search by meaning) as a switch, off by default | Same need: the right entry must be found although users word questions differently; switched on only if a measurement shows a gain | Suggested by the lecturer in the coaching of 20 Nov 2026; measured on 5 Dec 2026: recall@4 unchanged; without the reranker it lifts the first hit as much as the reranker does, for 1.3 s more per question. Off (SPEC §6, §8) |
| Retrieval of the best four entries instead of the whole pack | The prompt stays small as the pack grows during hypercare | Report Table 2 and §4.4 (who decided what) |
| Visibility filter twice in code, failing closed | The pack holds internal and confidential entries (2 and 1 in pack B); limits belong in code, not only in the prompt | Pack B README; SAI1 GenAI lecture |
| The model sees only the current question, not the earlier ones of a chat | An answer must rest only on approved content, here the entries retrieved for this question | Interview S01 |
| Optional masking of the question | Users may type residents' data into the chat | Report Tables 4 (what remains) and 6 (main risks) |
| Logs without question or answer text | Logging without personal data | Report Table 4 |
| Prompt versions as files, logged with every answer | The team compares four prompting approaches and reports results per version | Report §4.4 and Table 3 (results) |

## Tests

```bash
python -m pytest        # from inside sai1/, with the environment active
python -m ruff check .  # lint, settings in ruff.toml
```

One test file per group of build slices (SPEC §10). The tests need no API
key, no network and no model download: the answer model is replaced by a fake
that returns scripted replies, and the search index test uses a fake
embedding model. They cover reading the pack, the visibility filter and the
leak test, the reply check, the hand-over, the prompt versions and the
thinking effort, the evaluation, HyDE (with a fake draft model) and the
platform rules (pinned dependencies and models, documented settings, logs
without text, the container image) and the page's endpoints with the sign-in. CI runs the lint and the tests on every
pull request, together with the pack's freeze and format checks and a build of
the page.

## Evaluation

```bash
python -m rag.eval.run_eval --gold /path/to/gold.json        # pack B and B-base
RAG_SYSTEM_PROMPT=prompts/system_rodes.md python -m rag.eval.run_eval --gold /path/to/gold.json
python -m rag.eval.judge data/eval/<run>/rating.csv           # LLM judge fills in the sheet (JUDGE_* settings)
python -m rag.eval.run_eval --summarise data/eval/<run>/rating.csv
python -m rag.eval.eval_retrieval --gold /path/to/gold.json  # retrieval only; the HyDE rows need the API key
```

`run_eval` writes, per pack, `data/eval/<time>_<pack>_<prompt>/results.json`
(settings, automatic metrics, one record per case) and `rating.csv`. The
settings record the model, the thinking effort, the prompt version and its
sha256, the pack's freeze fingerprint and the commit. The code measures answer
type, correct source, the leak test, recall@4, MRR, the hand-over rates and the
near-duplicate slots. People, or an LLM judge from outside the Claude family
validated against them, rate the required points and "do not say" violations
in `rating.csv`; `--summarise` totals them. `rag.eval.judge` is that judge, the
same model and prompt as in SAI2 (`gpt-oss:120b` there, any OpenAI-compatible
endpoint here); it refuses Claude models. It is not validated against human
labels yet, so its counts are provisional. Main test, extra test and
behaviour cases are reported separately (SPEC §8). To cite a run in the
report, add it to [`results/`](results/) without its question and answer
texts, as the README there describes, until the team agrees to share the gold
texts with the graders.

`eval_retrieval` prints recall@1, recall@4, MRR and latency for four
set-ups (dense or hybrid search, without or with the reranker); these need no
API key. With `LLM_BACKEND=anthropic` and a key it adds the same four set-ups
with HyDE: one draft per question, written once by `RAG_HYDE_MODEL` and used
in all four rows, with the time of the draft calls reported next to them.
Without a key, or with `--no-hyde`, the HyDE rows are left out and a note
says so. Drafts differ from call to call, so one run is one sample. To see
what HyDE does to the answers, run `RAG_HYDE=1 python -m rag.eval.run_eval`
next to a run without it and compare the hand-over rates as well: the run
records whether HyDE was on and how many drafts fell back.

Inputs: the gold standard `gold.json` is held by the project team outside the
repository, because its questions come from the real interviews; ask the team
for it to rerun the main test. The main test also needs `targets_b.json` and
`expected_b.json`, which the pack's blind coverage check wrote into
`Hypercare_Pack_B_v2.0/tests/` (final verdicts of 26 November 2026). Without
them (or without `--gold`) the main test is skipped with a note, and the extra
test and the behaviour cases still run. A case whose model call fails is
recorded as an error and the run goes on.

**Results:** the runs of 5 December 2026 (four prompt versions and HyDE, on
pack B and B-base, plus the retrieval benchmark) are in
[`results/`](results/README.md), without question and answer texts.

**Note on the pack's own documentation.** `Hypercare_Pack_B_v2.0/README.md`
and its datasheet describe the SAI2 set-up: there the assistant answers with
Qwen2.5-7B, and `gold.json` "is in the prototype repo". For this MVP the
default answer model is `claude-opus-5-5` (SPEC §6) and `gold.json` is not in
this repository. The pack's rule that the LLM judge comes from outside the
Claude family applies all the more, because a Claude model both wrote the pack
and answers the questions. Its test table still marks part a of the extra
test (the gold questions that contradict pack B) "to do": it was not written,
so this MVP was not tested on it, and part b (P1-P3) ran as it stands. The
pack folder is frozen, so it is corrected here rather than there.

## Deployment

The deployed MVP runs at **https://floorwalker.widmerwebsites.ch**; the
project team gives out the password.

- **What runs:** the image that CI publishes from `main`,
  `ghcr.io/trueju/floorwalker:sha-<commit>`: this folder's code, pack B,
  bge-m3 and the search index, without the reranker (`RAG_RERANK=0`, see
  [Run with Docker](#run-with-docker)). Answers come from `claude-opus-5-5`
  through the Anthropic API, as in the evaluation.
- **Where:** a virtual server of its own (4 vCPU, 8 GB) in a team member's
  Infomaniak Public Cloud project in Switzerland, behind Cloudflare and Caddy.
  Its set-up (Docker, proxy, firewall, monitoring with an alert) is
  in that team member's infrastructure repository, which is not public.
  That team member, Julien Widmer, wrote the infrastructure by hand as code
  (OpenTofu and cloud-init) for his own web hosting; the MVP runs on a stack
  of its own from it, with a firewall that lets only Cloudflare through,
  Fail2ban, automatic security updates, encrypted secrets and central
  monitoring with an uptime alert. The server runs the image with a `.env` of
  its own:
  `ANTHROPIC_API_KEY`, `RAG_ACCESS_PASSWORD`, `RAG_TEAM_PASSWORD`.
- **Why not the lecturer's Azure set-up:** Azure Container Apps scale the
  container to zero when nobody uses it. The search needs 2.4 GB of memory and
  loads bge-m3 after every pause, so a juror would wait for a cold start;
  always on with that memory, it would use up the student credit quickly. The
  server keeps the app loaded, and the questions and issues stay on a server
  in Switzerland (the answers still come from Anthropic).
- **Cost:** about CHF 15 a month for the server, plus the Anthropic API per
  question. The key is used only here, in a workspace with a spend limit.
- **Sign-in:** one shared password, then a cookie for 30 days. Without it
  every endpoint but the health check, the state and the sign-in answers 401, so nobody can spend the
  API key without the password.
- **When something fails:** the container restarts by itself, and the
  monitoring alerts the team member who runs the server. A failure of the
  answer model shows a note with the hand-over button.
- **Updates** are by hand: after a merge, the server is set to the new tag.
  A new image starts with an empty list of handed-over issues (Known issues).
- The server is removed after the grading.

## Install and update on a server

Without Docker, a Linux server needs:

1. **Install** Python 3.12, then in `sai1/`: `python3.12 -m venv .venv` and
   `.venv/bin/pip install -r requirements.txt` (the runtime dependencies,
   without pytest and ruff). With pipenv instead: in a folder without a
   `Pipfile`, `pipenv install` imports `requirements.txt` (checked with a
   one-package file only). On a server without a GPU, `uv pip sync
   --torch-backend cpu requirements-cpu.txt` installs the same versions
   without the CUDA libraries (about 1.7 GB instead of about 6 GB).
2. **Settings:** a `.env` in `sai1/` (or `RAG_ENV_PATH` pointing to a file
   outside the repository) with `ANTHROPIC_API_KEY`, `RAG_ACCESS_PASSWORD`
   and, for the team's list, `RAG_TEAM_PASSWORD`. It is gitignored; never
   commit it.
3. **Index:** `.venv/bin/python -m rag.build_index` once. It downloads the two
   pinned models from huggingface.co and needs internet access; they are
   cached in the home folder (`~/.cache/llama_index` and
   `~/.cache/huggingface`), so the app itself then needs no access to Hugging
   Face.
4. **Start:** `.venv/bin/uvicorn app:app --host 0.0.0.0 --port 7860` serves on
   port 7860 (`python app.py` listens only on the same computer).
   Put HTTPS in front of it, and set `RAG_ACCESS_PASSWORD` unless the app is
   meant to be public. Up to four questions are answered at the same time.
5. **Data:** keep `sai1/data/` on persistent storage: the index, the
   handed-over issues and the logs live there.

**After a merge into `main`:** pull, run `.venv/bin/pip install -r
requirements.txt` again (versions may have changed), and run
`.venv/bin/python -m rag.build_index --rebuild` whenever the pack or the
indexed text has changed; then restart the app. Until then the app answers
that it is not set up yet.

## Run with Docker

One image and one container, for a Linux server without a GPU. An HTTPS proxy
on the same server (Caddy below) passes the requests on to it. The image holds
the code, the frozen pack, the pinned packages with a CPU-only torch
([requirements-cpu.txt](requirements-cpu.txt)), bge-m3 at its pinned commit
and the search index, built from the pack while the image is built. It holds
no key and no data, has no reranker (`RAG_RERANK=0`) and never contacts
Hugging Face. The server needs Docker with the Compose plugin, about 4 GB of
memory for the app (the search peaked at 2.4 GB in a measurement; the
container used 0.9 GB after its first answer) and about 10 GB of free disk
(the image is 4.4 GB).

**First start**, in a clone of this repository:

```bash
cd floorwalker/sai1
cp .env.example .env     # write ANTHROPIC_API_KEY, RAG_ACCESS_PASSWORD and RAG_TEAM_PASSWORD into it
chmod 600 .env
docker compose build     # downloads bge-m3 and builds the index into the image
docker compose up -d     # serves on 127.0.0.1:7860 only
docker compose ps        # "healthy" after about half a minute
docker compose logs -f app
```

To run the published image instead of building one, add
`image: ghcr.io/trueju/floorwalker:sha-<commit>` under `app:` in
`compose.yaml` and run `docker compose pull` instead of `docker compose
build`. Every commit on `main` has one, tagged with the first seven
characters of its hash (the repository's Packages on GitHub); the server ran
`sha-5c7e03c` at the hand-in. With Podman instead of Docker, start its socket
first (`systemctl --user start podman.socket`) and point `DOCKER_HOST` at it.

The handed-over issues and the logs are in the volume `floorwalker_data`. It
stays when the container is replaced; `docker compose down -v` deletes it.
`docker compose cp app:/app/sai1/data/handover .` copies the issues out. The
container answers `GET /api/health` without a sign-in, for health checks.

**HTTPS:** point the DNS record of the subdomain to the server and add it to
Caddy on the server (`/etc/caddy/Caddyfile`). Caddy gets the certificate
itself:

```
floorwalker.example.org {
	reverse_proxy 127.0.0.1:7860
}
```

**Update** after a merge into `main`:

```bash
git pull
docker compose build     # the index is built again, so a pack change needs nothing more
docker compose up -d     # replaces the container, keeps the volume
docker image prune -f    # removes the replaced image
```

**Speed without a GPU.** Without the reranker the search took 0.08 s per
question on a laptop on 10 December 2026 (2.4 GB of memory); with it, 7.8 s
(4.3 GB). Most of the waiting is the answer model. The first question after a
start would also load bge-m3; the image sets `RAG_WARM_UP=1`, so the app does
that in the background right after it starts. `RAG_RERANK=1` in the container
also needs `HF_HUB_OFFLINE=0` and internet access, because the reranker is
not in the image.

**Before the address is public.** Every answer is a paid request to
`claude-opus-5-5` (up to 16,000 output tokens), and the app does not limit how
often one visitor asks (Known issues). Set up:

- **Sign-in:** `RAG_ACCESS_PASSWORD`, long and random (`openssl rand -hex
  24`); without it anyone who knows the address can ask.
- **Spend limit:** an API key of its own for the server, in a workspace with a
  spend limit (Claude Console), so that misuse ends at that amount.
- **Rate limit at the edge:** for example Cloudflare in front of the server,
  with a rate-limiting rule for `/api/login`, `/api/ask` and `/api/handover`;
  the app does not limit wrong passwords.
- **Team password:** `RAG_TEAM_PASSWORD` long and random as well.

## Known issues

- The evaluation is small: 7 main questions, 3 extra questions and 3 behaviour cases, one sample per configuration ([results/](results/README.md)). In every valid run the model answered the four questions the pack covers only in part instead of handing them over.
- The chain-of-thought prompt (`system_cot.md`) is declined by `claude-opus-5-5`: its instruction to write the reasoning between `<think>` tags ends every request with the stop reason `refusal`. The app now treats a refusal as a failure of the answer service; the prompt was not tried with a local model.
- Gold question G12 asks for a key user, but its contact entries (KO-02, KO-03) are never retrieved, so it is always handed over; whether its gold type "Escalate to a person" counts as an answer or a hand-over is for the team to decide ([results/](results/README.md)).
- The reply check covers the "Sources:" line only: an answer can still point the user to an entry it took from a cross-reference without having it in its context (seen in two HyDE answers).
- The LLM judge is not validated against human labels, and its verdicts were found to be noisy; its counts are provisional.
- HyDE (`RAG_HYDE=1`) showed no gain on 5 Dec 2026 (same recall@4 in all eight set-ups, about 1.3 s more per question), so it stays off. With HyDE on, the question goes to Anthropic twice.
- On a CPU the reranker takes about 8–10 s per question; on the nine test cases it improved only the first hit of the hybrid search (recall@1 0.556 to 0.667), not recall@4. The container image and the deployed MVP therefore run without it (0.08 s per search, measured for the search alone, not end to end); the cases are too few to be sure it never helps.
- Each question is answered on its own: no follow-ups, and the assistant cannot ask back, although some gold answers start with a clarifying question.
- The hand-over ends in a file: no ticket system, no notification, and no contact field, so the team can only answer users who keep their issue number. Issue status is not changed in the app.
- No accounts: one shared password opens the page and a second one the team's list, and the app does not limit wrong attempts (the deployed MVP is behind Cloudflare's rules). Anyone signed in can call the endpoints without the page, without a rate limit.
- On the deployed server the handed-over issues and the logs live in the container: a restart keeps them, a new image starts empty.
- With `LLM_BACKEND=anthropic`, questions and the retrieved entries go to Anthropic; real use needs a data processing agreement or a self-hosted model (report Table 4).
- Masking is optional and not anonymisation: a name without a salutation ("Anna Keller") or health details in plain words are not masked.
- Open known problems and contacts are not loaded into every context, although the report (Table 6, main risks) lists this as a mitigation.
- Tokens and cost per answer are not measured; the answer log records the time and the effort only.
- The pack is a snapshot (day 3 of the go-live); live ticket status is not looked up.
- The lock files are compiled for Python 3.12 on Linux, Windows and macOS; the install was tested on Linux only, and it fails on Intel Macs and macOS 13. They hold no hashes. On Linux, torch brings about 4 GB of CUDA libraries with `requirements.txt`, also on computers without a GPU; `requirements-cpu.txt`, which the container installs, leaves them out. `anthropic` is capped below 2, because version 2 breaks the llama-index integration; a test sends a real request through both libraries to a local fake endpoint.
- The behaviour cases and the prompt examples were written with Claude; a team member who did not write the prompts should review them.

## Origin

Built on the RAG base of the SAI3 project (Building AI Applications, BFH,
spring 2026) by Julien Widmer and Yannic Doutaz, adapted to the hypercare use
case for SAI1. Pack B and the interviews behind it come from the module SAI2
(Innovation through Generative AI) by Spahr, Widmer, Piller and Zeiter.
