# Builds the model's context from the retrieved entries; checks visibility a second time.
from __future__ import annotations

from pathlib import Path

from rag.config import MAX_CONTEXT_CHARS
from rag.documents import is_allowed, load_documents


def context_text(source_id: str, directory: Path | None = None) -> str:
    doc = load_documents(directory).get(source_id)
    # second visibility check: the index should only hold user-facing entries already
    if doc is None or not is_allowed(doc):
        return ""
    return doc.text


def build_context(source_ids: list[str], directory: Path | None = None) -> tuple[str, list[str]]:
    """One block per entry, headed by ID and title, up to MAX_CONTEXT_CHARS.

    Returns (context, ids); only the returned ids count as valid answer sources.
    """
    docs = load_documents(directory)
    parts: list[str] = []
    used_ids: list[str] = []
    used = 0
    for sid in source_ids:
        text = context_text(sid, directory)
        if not text:
            continue
        block = f"## {docs[sid].title}\n{text}"
        if used + len(block) > MAX_CONTEXT_CHARS and parts:
            break
        parts.append(block[:MAX_CONTEXT_CHARS])
        used_ids.append(sid)
        used += len(block)
    return "\n\n".join(parts), used_ids
