# Optional HyDE: a draft answer that only feeds the search by meaning, never the answer.
from __future__ import annotations

import sys
import time
from dataclasses import dataclass

from llama_index.core.base.llms.types import ChatMessage

from rag.config import (
    ANTHROPIC_API_KEY,
    HYDE_MAX_TOKENS,
    HYDE_MODEL_NAME,
    HYDE_PROMPT,
    HYDE_TIMEOUT_S,
    LLM_BACKEND,
)


class NoDraft(RuntimeError):
    pass


def unavailable() -> str:
    """Why no draft can be written with the current settings, or "" if one can."""
    if LLM_BACKEND != "anthropic":
        return f"the draft needs LLM_BACKEND=anthropic (it is {LLM_BACKEND!r})"
    if not ANTHROPIC_API_KEY:
        return "the draft needs ANTHROPIC_API_KEY"
    return ""


def write_draft(question: str) -> str:
    from llama_index.llms.anthropic import Anthropic

    reason = unavailable()
    if reason:
        raise NoDraft(reason)
    # max_retries=0 since the integration defaults to 10. No temperature is sent for
    # haiku-5-5, which accepts none.
    llm = Anthropic(
        model=HYDE_MODEL_NAME,
        api_key=ANTHROPIC_API_KEY,
        max_tokens=HYDE_MAX_TOKENS,
        timeout=HYDE_TIMEOUT_S,
        max_retries=0,
        thinking_dict={"type": "disabled"},
        additional_kwargs={"output_config": {"effort": "low"}},
    )
    response = llm.chat([
        ChatMessage(role="system", content=HYDE_PROMPT),
        ChatMessage(role="user", content=question),
    ])
    # a declined request comes back as a normal reply with stop_reason "refusal"
    if (response.raw or {}).get("stop_reason") == "refusal":
        raise NoDraft("the draft model declined the question")
    text = (response.message.content or "").strip()
    if not text:
        raise NoDraft("the draft model returned no text")
    return text   # a draft cut off at max_tokens is still fine to search with


@dataclass(frozen=True)
class Draft:
    text: str | None
    latency_s: float

    @property
    def status(self) -> str:
        return "used" if self.text else "fallback"


def draft_for(question: str) -> Draft:
    """Never raises; text is None on any failure. Pass the already redacted question."""
    t0 = time.perf_counter()
    try:
        text = write_draft(question)
    except Exception as exc:  # optional step, must never break the answer
        # error type only: the message could echo the question
        status = getattr(exc, "status_code", None)
        detail = type(exc).__name__ + (f", HTTP {status}" if status else "")
        if isinstance(exc, NoDraft):
            detail = str(exc)
        print(f"[floorwalker] no HyDE draft ({detail}); searching with the question",
              file=sys.stderr)
        text = None
    return Draft(text=text, latency_s=round(time.perf_counter() - t0, 2))
