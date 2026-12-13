# Answer model backends (Anthropic, OpenAI, a local model) and streaming without the thinking part.
from __future__ import annotations

import os
from collections.abc import Iterable, Iterator

from llama_index.core.base.llms.types import ChatMessage
from llama_index.core.llms import LLM

from rag.config import (
    ANTHROPIC_API_KEY,
    ANTHROPIC_MODEL_NAME,
    LLM_BACKEND,
    LLM_EFFORT,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
    LOCAL_CONTEXT_WINDOW,
    LOCAL_MODEL_NAME,
    LOCAL_MODEL_URL,
    OPENAI_MODEL_NAME,
)

THINK_OPEN = "<think>"
THINK_CLOSE = "</think>"


class ModelNotConfigured(RuntimeError):
    pass


class ModelRefused(RuntimeError):
    pass


def get_llm() -> LLM:
    if LLM_BACKEND == "anthropic":
        from llama_index.llms.anthropic import Anthropic

        if not ANTHROPIC_API_KEY:
            raise ModelNotConfigured(
                "LLM_BACKEND='anthropic' requires ANTHROPIC_API_KEY in your .env"
            )
        # temperature is dropped for current Claude models (ANTHROPIC_NO_TEMP_MODELS)
        return Anthropic(
            model=ANTHROPIC_MODEL_NAME,
            api_key=ANTHROPIC_API_KEY,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
            timeout=180,
            # forwarded to messages.create
            additional_kwargs={"output_config": {"effort": LLM_EFFORT}} if LLM_EFFORT else {},
        )
    if LLM_BACKEND == "openai":
        from llama_index.llms.openai import OpenAI

        if not os.getenv("OPENAI_API_KEY"):  # read by the OpenAI library itself
            raise ModelNotConfigured("LLM_BACKEND='openai' requires OPENAI_API_KEY in your .env")

        return OpenAI(
            model=OPENAI_MODEL_NAME,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
    if LLM_BACKEND == "local":
        from llama_index.llms.openai_like import OpenAILike

        return OpenAILike(
            model=LOCAL_MODEL_NAME,
            api_base=LOCAL_MODEL_URL,
            api_key="sk-local",
            is_chat_model=True,
            is_function_calling_model=False,
            context_window=LOCAL_CONTEXT_WINDOW,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
            timeout=180,
        )
    raise ModelNotConfigured(
        f"Unknown LLM_BACKEND: {LLM_BACKEND!r} (expected: anthropic|local|openai)"
    )


def effort_label() -> str:
    return LLM_EFFORT if LLM_BACKEND == "anthropic" and LLM_EFFORT else "-"


def model_label() -> str:
    return {
        "anthropic": ANTHROPIC_MODEL_NAME,
        "openai": OPENAI_MODEL_NAME,
        "local": LOCAL_MODEL_NAME,
    }.get(LLM_BACKEND, LLM_BACKEND)


def strip_think(deltas: Iterable[str]) -> Iterator[str]:
    """Drop a leading <think>...</think> block (CoT prompt, some local models).

    A state machine rather than a regex because the tags can be split across deltas.
    """
    state = "start"
    buf = ""
    for delta in deltas:
        if not delta:
            continue
        if state == "answer":
            yield delta
            continue
        buf += delta

        if state == "start":
            stripped = buf.lstrip()
            if stripped.startswith(THINK_OPEN):
                state = "think"
                buf = stripped[len(THINK_OPEN):]
            elif len(stripped) < len(THINK_OPEN) and THINK_OPEN.startswith(stripped):
                continue
            else:
                state = "answer"
                if buf:
                    yield buf
                buf = ""
                continue

        if state == "think":
            idx = buf.find(THINK_CLOSE)
            if idx == -1:
                # keep enough of the tail to catch a split closing tag
                buf = buf[-(len(THINK_CLOSE) - 1):]
            else:
                state = "answer"
                rest = buf[idx + len(THINK_CLOSE):].lstrip("\n")
                buf = ""
                if rest:
                    yield rest
    if state == "start" and buf:
        yield buf


def stream_answer(
    llm: LLM, prompt: str, system_prompt: str | None = None
) -> Iterator[str]:
    messages = []
    if system_prompt:
        messages.append(ChatMessage(role="system", content=system_prompt))
    messages.append(ChatMessage(role="user", content=prompt))
    last = None

    def deltas():
        nonlocal last
        for chunk in llm.stream_chat(messages):
            last = chunk
            yield chunk.delta or ""

    yield from strip_think(deltas())
    # Claude can decline a request: no text, stop reason "refusal"
    if last is not None and last.message.additional_kwargs.get("stop_reason") == "refusal":
        raise ModelRefused("the answer model declined the request")
