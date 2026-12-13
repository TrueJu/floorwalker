# One question end to end: masking, search, context, model call, reply check and the answer log.
from __future__ import annotations

import json
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import lru_cache, wraps
from pathlib import Path

import chromadb
from llama_index.core import VectorStoreIndex
from llama_index.core.llms.mock import MockLLM
from llama_index.core.postprocessor import SentenceTransformerRerank
from llama_index.core.retrievers import BaseRetriever, QueryFusionRetriever
from llama_index.core.retrievers.fusion_retriever import FUSION_MODES
from llama_index.core.schema import QueryBundle
from llama_index.vector_stores.chroma import ChromaVectorStore

from rag.build_index import get_embed_model, model_error, reranker_files
from rag.config import (
    ALLOWED_VISIBILITY,
    ANSWER_LOG_PATH,
    BM25_LANGUAGE,
    CHROMA_PATH,
    COLLECTION_NAME,
    CORPUS_DIR,
    EMBED_MODEL_NAME,
    EMBED_MODEL_REVISION,
    HYDE_ENABLED,
    HYDE_MODEL_NAME,
    HYDE_PROMPT_VERSION,
    PROMPT_VERSION,
    REDACT_ENABLED,
    RERANK_DEVICE,
    RERANK_ENABLED,
    RERANK_MODEL,
    RERANK_MODEL_REVISION,
    RETRIEVAL_CANDIDATES,
    RETRIEVAL_MODE,
    SYSTEM_PROMPT,
    TOP_K,
    TOP_SOURCES,
    render_user_prompt,
    resolve_device,
)
from rag.context import build_context
from rag.hyde import draft_for
from rag.llm import effort_label, get_llm, model_label, stream_answer
from rag.nodes import all_nodes
from rag.redaction import redact
from rag.reply import Reply, parse_reply


def _load_once(loader):
    # the lock stops concurrent first requests from loading the models twice
    cached = lru_cache(maxsize=1)(loader)
    lock = threading.Lock()

    @wraps(loader)
    def load():
        with lock:
            return cached()

    load.cache_clear = cached.cache_clear
    return load


class SearchIndexError(RuntimeError):
    """Index missing or out of date with the pack."""


class SearchModelError(RuntimeError):
    pass


@_load_once
def load_index() -> VectorStoreIndex:
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    try:
        collection = client.get_collection(COLLECTION_NAME)
    except Exception as exc:
        raise SearchIndexError(
            f"No search index '{COLLECTION_NAME}' in {CHROMA_PATH}. "
            "Build it first: python -m rag.build_index"
        ) from exc

    # BM25 is built from the pack files at startup, the vectors come from the stored
    # index; after a pack change without a rebuild they would search different texts
    stored = collection.get(include=["metadatas"])
    indexed = {i: (m or {}).get("text_sha256")
               for i, m in zip(stored["ids"], stored["metadatas"], strict=True)}
    expected = {node.node_id: node.metadata["text_sha256"] for node in all_nodes()}
    if indexed != expected:
        raise SearchIndexError(
            f"The search index '{COLLECTION_NAME}' does not match the pack in {CORPUS_DIR} "
            f"({len(indexed)} indexed, {len(expected)} user-facing entries). "
            "Rebuild it: python -m rag.build_index --rebuild"
        )

    try:
        embed_model = get_embed_model()
    except Exception as exc:
        raise SearchModelError(model_error(EMBED_MODEL_NAME, EMBED_MODEL_REVISION, exc)) from exc
    return VectorStoreIndex.from_vector_store(
        vector_store=ChromaVectorStore(chroma_collection=collection),
        embed_model=embed_model,
    )


@_load_once
def _bm25_retriever() -> BaseRetriever:
    import Stemmer
    from llama_index.retrievers.bm25 import BM25Retriever

    nodes = all_nodes()
    return BM25Retriever.from_defaults(
        nodes=nodes,
        similarity_top_k=RETRIEVAL_CANDIDATES,
        stemmer=Stemmer.Stemmer(BM25_LANGUAGE),
        language=BM25_LANGUAGE,
    )


@_load_once
def _reranker() -> SentenceTransformerRerank:
    try:
        return SentenceTransformerRerank(
            model=reranker_files(), top_n=TOP_K, device=resolve_device(RERANK_DEVICE),
            trust_remote_code=False,
        )
    except Exception as exc:
        raise SearchModelError(model_error(RERANK_MODEL, RERANK_MODEL_REVISION, exc)) from exc


def _candidate_retriever(mode: str, candidates: int) -> BaseRetriever:
    dense = load_index().as_retriever(similarity_top_k=candidates)
    if mode == "dense":
        return dense
    if mode != "hybrid":
        raise ValueError(f"Unknown retrieval mode: {mode!r} (expected: dense|hybrid)")

    # dense for paraphrased questions, BM25 for exact terms like program names and IDs
    return QueryFusionRetriever(
        [dense, _bm25_retriever()],
        mode=FUSION_MODES.RECIPROCAL_RANK,
        similarity_top_k=candidates,
        num_queries=1,  # fuse the two result lists only, no rewritten queries
        use_async=False,
        # never called with num_queries=1, but without it llama-index creates a default
        # OpenAI client, which fails when OPENAI_API_KEY isn't set
        llm=MockLLM(),
    )


def _source_id(hit) -> str:
    return hit.metadata.get("source_id") or hit.node_id


def retrieve_sources(
    query: str,
    top_k: int = TOP_K,
    *,
    mode: str | None = None,
    rerank: bool | None = None,
    dense_text: str | None = None,
) -> list[tuple[str, float]]:
    """Ranked (entry ID, score) pairs, best first.

    dense_text (the HyDE draft) replaces the query for the dense search only; BM25 and
    the reranker always get the query.
    """
    mode = RETRIEVAL_MODE if mode is None else mode
    rerank = RERANK_ENABLED if rerank is None else rerank
    candidates = max(RETRIEVAL_CANDIDATES, top_k) if rerank else top_k

    search: str | QueryBundle = query
    if dense_text:
        # the vector retriever embeds custom_embedding_strs, BM25 reads query_str, and
        # fusion hands the same bundle to both (llama-index-core 0.14.26)
        search = QueryBundle(query_str=query, custom_embedding_strs=[dense_text])
    hits = _candidate_retriever(mode, candidates).retrieve(search)

    # in case the index was built with other visibility settings
    hits = [h for h in hits if h.metadata.get("visibility") in ALLOWED_VISIBILITY]
    if rerank:
        hits = _reranker().postprocess_nodes(hits, QueryBundle(query))[:top_k]

    ranked: dict[str, float] = {}
    for hit in hits:
        sid = _source_id(hit)
        if sid not in ranked:
            ranked[sid] = hit.score or 0.0
    return list(ranked.items())


@dataclass(frozen=True)
class Result:
    reply: Reply
    retrieved: list[str]      # entry IDs given to the model, best first
    prompt_version: str
    model: str
    pack: str
    latency_s: float
    # everything the search returned, best first; the evaluation ranks on this
    ranked: list[str] = field(default_factory=list)
    hyde: str = "off"         # "off", "used" or "fallback"
    hyde_latency_s: float | None = None   # time of the draft call, part of latency_s


def answer_stream(query: str) -> Iterator[str | Result]:
    """Yields the reply text so far while it streams, then one Result. No chat history."""
    t0 = time.perf_counter()
    # first, so a missing key is reported at once and not after loading the search
    llm = get_llm()
    question = redact(query) if REDACT_ENABLED else query

    # the draft only feeds the search, never the answer model
    draft = draft_for(question) if HYDE_ENABLED else None
    if draft and draft.text:
        ranked = retrieve_sources(question, dense_text=draft.text)
    else:
        ranked = retrieve_sources(question)
    context, context_ids = build_context([sid for sid, _ in ranked[:TOP_SOURCES]])

    if not context_ids:
        # nothing matched, no need to ask the model
        reply = Reply(kind="handover", text="", reason="no pack entry matched the question")
    else:
        raw = ""
        prompt = render_user_prompt(context, question)
        for delta in stream_answer(llm, prompt, SYSTEM_PROMPT):
            raw += delta
            yield raw
        reply = parse_reply(raw, context_ids)

    result = Result(
        reply=reply,
        retrieved=context_ids,
        prompt_version=PROMPT_VERSION,
        model=model_label(),
        pack=CORPUS_DIR.name,
        latency_s=round(time.perf_counter() - t0, 2),
        ranked=[sid for sid, _ in ranked],
        hyde=draft.status if draft else "off",
        hyde_latency_s=draft.latency_s if draft else None,
    )
    log_answer(result)
    yield result


# the page and the evaluation wait for the whole reply; answer_stream is there for
# callers that show the text as it arrives
def answer(query: str) -> Result:
    result = None
    for item in answer_stream(query):
        result = item
    return result


def log_answer(result: Result) -> None:
    """Log IDs, settings and timing; never the question, answer text or HyDE draft."""
    record = {
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "kind": result.reply.kind,
        "reason": result.reply.reason,
        "sources": result.reply.sources,
        "rejected_sources": result.reply.rejected,
        "retrieved": result.retrieved,
        "prompt_version": result.prompt_version,
        "model": result.model,
        "effort": effort_label(),
        "pack": result.pack,
        "latency_s": result.latency_s,
    }
    if result.hyde != "off":
        record |= {
            "hyde": result.hyde,
            "hyde_model": HYDE_MODEL_NAME,
            "hyde_prompt_version": HYDE_PROMPT_VERSION,
            "hyde_latency_s": result.hyde_latency_s,
        }
    append_jsonl(ANSWER_LOG_PATH, record)


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
