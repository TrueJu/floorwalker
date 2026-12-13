# Turns the user-facing pack entries into search nodes; other entries never get here.
from __future__ import annotations

import hashlib
from collections.abc import Iterable

from llama_index.core.schema import TextNode

from rag.documents import Document, user_facing_documents


def build_nodes(documents: Iterable[Document]) -> list[TextNode]:
    # one node per entry, no splitting: the longest entry is ~1,300 chars
    nodes = []
    for doc in documents:
        meta = {**doc.metadata, "source_id": doc.source_id, "title": doc.title,
                "visibility": doc.visibility, "text_sha256": text_fingerprint(doc.search_text)}
        keys = list(meta)  # metadata is for filtering and display, never embedded
        nodes.append(TextNode(
            id_=doc.source_id,
            text=doc.search_text,
            metadata=meta,
            excluded_embed_metadata_keys=keys,
            excluded_llm_metadata_keys=keys,
        ))
    return nodes


def text_fingerprint(text: str) -> str:
    """Stored on each node so the pipeline can detect a stale index."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def all_nodes() -> list[TextNode]:
    return build_nodes(user_facing_documents().values())
