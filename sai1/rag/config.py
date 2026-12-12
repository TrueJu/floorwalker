# Every setting, read once from the environment (.env); defaults in .env.example.
from __future__ import annotations

import os
import re
from functools import cache
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _env_flag(name: str, default: str) -> bool:
    return os.getenv(name, default) not in ("0", "false", "False", "")


def _resolve_env_path() -> Path:
    explicit = os.environ.get("RAG_ENV_PATH")
    if explicit:
        return Path(explicit).expanduser()
    return PROJECT_ROOT / ".env"


load_dotenv(_resolve_env_path())


def _path(name: str, default: Path) -> Path:
    # relative to sai1/, not the cwd
    value = Path(os.getenv(name, str(default))).expanduser()
    return value if value.is_absolute() else (PROJECT_ROOT / value).resolve()


CORPUS_DIR = _path("RAG_CORPUS_DIR", PROJECT_ROOT.parent / "Hypercare_Pack_B_v2.0" / "pack_b_v2")
CHROMA_PATH = _path("RAG_CHROMA_PATH", PROJECT_ROOT / "data" / "chroma_db")
# one collection per pack folder, so switching packs never mixes entries
COLLECTION_NAME = re.sub(r"[^A-Za-z0-9_-]", "_", CORPUS_DIR.name).strip("_-") or "pack"

# the logs hold IDs and settings only, never question or answer text
FEEDBACK_PATH = _path("RAG_FEEDBACK_PATH", PROJECT_ROOT / "data" / "feedback" / "feedback.jsonl")
ANSWER_LOG_PATH = _path("RAG_ANSWER_LOG_PATH", PROJECT_ROOT / "data" / "logs" / "answers.jsonl")
HANDOVER_PATH = _path("RAG_HANDOVER_PATH", PROJECT_ROOT / "data" / "handover" / "issues.jsonl")
EVAL_DIR = PROJECT_ROOT / "data" / "eval"   # evaluation runs (rag/eval/run_eval.py)

# Entries are labelled nutzerseitig (user-facing), intern or vertraulich. Only these
# labels are indexed and can reach the model.
ALLOWED_VISIBILITY = tuple(
    v.strip()
    for v in os.getenv("RAG_ALLOWED_VISIBILITY", "nutzerseitig").split(",")
    if v.strip()
)
if not ALLOWED_VISIBILITY:
    raise ValueError(
        "RAG_ALLOWED_VISIBILITY is empty. Name at least one label, normally 'nutzerseitig'."
    )

# Pinned to a Hugging Face commit. Another model name runs unpinned unless its
# revision is set too.
_EMBED_DEFAULT = ("BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181")
EMBED_MODEL_NAME = os.getenv("EMBED_MODEL", _EMBED_DEFAULT[0])
EMBED_MODEL_REVISION = os.getenv(
    "EMBED_MODEL_REVISION", _EMBED_DEFAULT[1] if EMBED_MODEL_NAME == _EMBED_DEFAULT[0] else ""
) or None
EMBED_DEVICE = os.getenv("EMBED_DEVICE", "auto")  # auto | cuda | mps | cpu
EMBED_MAX_LENGTH = 8192   # tokens; far above the longest pack entry
EMBED_BATCH_SIZE = 4

# search returns RETRIEVAL_CANDIDATES, the reranker keeps TOP_K, the model sees TOP_SOURCES
TOP_K = int(os.getenv("RAG_TOP_K", "8"))
TOP_SOURCES = int(os.getenv("RAG_TOP_SOURCES", "4"))
MAX_CONTEXT_CHARS = int(os.getenv("RAG_MAX_CONTEXT_CHARS", "40000"))

RETRIEVAL_MODE = os.getenv("RAG_RETRIEVAL_MODE", "hybrid")  # dense | hybrid
RETRIEVAL_CANDIDATES = int(os.getenv("RAG_RETRIEVAL_CANDIDATES", "24"))
# German stemming, so "Druckern" matches "Drucker"
BM25_LANGUAGE = "german"

RERANK_ENABLED = _env_flag("RAG_RERANK", "1")
_RERANK_DEFAULT = ("BAAI/bge-reranker-v2-m3", "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e")
RERANK_MODEL = os.getenv("RAG_RERANK_MODEL", _RERANK_DEFAULT[0])
RERANK_MODEL_REVISION = os.getenv(
    "RAG_RERANK_REVISION", _RERANK_DEFAULT[1] if RERANK_MODEL == _RERANK_DEFAULT[0] else ""
) or None
RERANK_DEVICE = EMBED_DEVICE

# HyDE: a small model drafts an answer and the dense search embeds the draft instead
# of the question. BM25, reranker and answer model still use the question.
HYDE_ENABLED = _env_flag("RAG_HYDE", "0")
# The request in rag/hyde.py (thinking off, low effort, no temperature) is made for
# haiku-5-5. Other models may reject it, and llama-index sends a temperature to models
# it doesn't know; every question then falls back to plain search.
HYDE_MODEL_NAME = os.getenv("RAG_HYDE_MODEL", "claude-haiku-5-5")
# seconds, no retry; after that the search just uses the question
HYDE_TIMEOUT_S = float(os.getenv("RAG_HYDE_TIMEOUT", "8"))
if HYDE_TIMEOUT_S <= 0:
    raise ValueError(f"RAG_HYDE_TIMEOUT={HYDE_TIMEOUT_S:g}: use a number of seconds above 0")
HYDE_MAX_TOKENS = 300     # pack entries are short; a cut-off draft still searches

# masks e-mails, numbers, dates, amounts and names after a salutation (best effort)
REDACT_ENABLED = _env_flag("RAG_REDACT", "0")

LLM_BACKEND = os.getenv("LLM_BACKEND", "anthropic")  # anthropic | local | openai
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL_NAME = os.getenv("ANTHROPIC_MODEL_NAME", "claude-opus-5-5")
OPENAI_MODEL_NAME = os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini")
LOCAL_MODEL_URL = os.getenv("LOCAL_MODEL_URL", "http://localhost:8090/v1")
LOCAL_MODEL_NAME = os.getenv("LOCAL_MODEL_NAME", "qwen2.5-7b-instruct")
LOCAL_CONTEXT_WINDOW = int(os.getenv("LOCAL_CONTEXT_WINDOW", "16384"))
# llama-index drops the temperature for current Claude models (ANTHROPIC_NO_TEMP_MODELS),
# so this only matters for local and openai
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
# Opus 5.5 always uses adaptive thinking and rejects an explicit enabled/disabled, so
# effort is the only knob. Empty: not sent.
LLM_EFFORT = os.getenv("LLM_EFFORT", "medium").strip()
if LLM_EFFORT not in ("", "low", "medium", "high", "xhigh", "max"):
    raise ValueError(f"LLM_EFFORT={LLM_EFFORT!r}: use low, medium, high, xhigh or max")
# max_tokens includes thinking (64k at xhigh/max per the migration guide). A truncated
# reply has no "Sources:" line and gets handed over.
_DEFAULT_MAX_TOKENS = (
    ("64000" if LLM_EFFORT in ("xhigh", "max") else "16000") if LLM_BACKEND == "anthropic"
    else "1024"
)
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", _DEFAULT_MAX_TOKENS))

if HYDE_ENABLED and LLM_BACKEND != "anthropic":
    raise ValueError(
        f"RAG_HYDE=1 needs LLM_BACKEND=anthropic (it is {LLM_BACKEND!r}): the HyDE draft is "
        "written by a Claude model, so the question would also go to Anthropic."
    )

# one file per system prompt version: zero-shot, RODES, few-shot, chain of thought
SYSTEM_PROMPT_PATH = _path("RAG_SYSTEM_PROMPT", PROJECT_ROOT / "prompts" / "system_zero_shot.md")
USER_PROMPT_PATH = PROJECT_ROOT / "prompts" / "user.md"  # fixed: rag/reply.py parses its format
# logged with every answer, e.g. "system_zero_shot"
PROMPT_VERSION = SYSTEM_PROMPT_PATH.stem

# the draft model only gets this prompt and the question, no pack content
HYDE_PROMPT_PATH = _path("RAG_HYDE_PROMPT", PROJECT_ROOT / "prompts" / "hyde_zero_shot.md")
HYDE_PROMPT_VERSION = HYDE_PROMPT_PATH.stem

# empty: the project team tab is switched off
TEAM_PASSWORD = os.getenv("RAG_TEAM_PASSWORD", "")
# empty: no sign-in, for running it on one's own computer
ACCESS_PASSWORD = os.getenv("RAG_ACCESS_PASSWORD", "")
# load the index and the embedding model in the background when the server starts
WARM_UP = _env_flag("RAG_WARM_UP", "0")


SYSTEM_PROMPT = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8").strip()
USER_PROMPT_TEMPLATE = USER_PROMPT_PATH.read_text(encoding="utf-8").strip()
HYDE_PROMPT = HYDE_PROMPT_PATH.read_text(encoding="utf-8").strip()


def render_user_prompt(context: str, query: str) -> str:
    """Substitute {context} and {query}, leaving any other braces alone."""
    return USER_PROMPT_TEMPLATE.replace("{context}", context).replace("{query}", query)


@cache
def resolve_device(value: str) -> str:
    if value != "auto":
        return value
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda"
        if torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"
