"""Build the Chroma index from the pack. Usage: python -m rag.build_index [--rebuild]"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import chromadb
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

from rag.config import (
    CHROMA_PATH,
    COLLECTION_NAME,
    CORPUS_DIR,
    EMBED_BATCH_SIZE,
    EMBED_DEVICE,
    EMBED_MAX_LENGTH,
    EMBED_MODEL_NAME,
    EMBED_MODEL_REVISION,
    RERANK_ENABLED,
    RERANK_MODEL,
    RERANK_MODEL_REVISION,
    resolve_device,
)
from rag.documents import load_documents, user_facing_documents
from rag.nodes import build_nodes


def get_embed_model() -> HuggingFaceEmbedding:
    return HuggingFaceEmbedding(
        model_name=EMBED_MODEL_NAME,
        device=resolve_device(EMBED_DEVICE),
        max_length=EMBED_MAX_LENGTH,
        embed_batch_size=EMBED_BATCH_SIZE,
        normalize=True,
        trust_remote_code=False,
        revision=EMBED_MODEL_REVISION,  # passed on to SentenceTransformer
    )


def reranker_files() -> str:
    """Path or name to load the reranker from, downloading the pinned commit if needed.

    The llama-index wrapper has no revision option, hence snapshot_download.
    """
    if not RERANK_MODEL_REVISION or Path(RERANK_MODEL).is_dir():
        return RERANK_MODEL
    from huggingface_hub import snapshot_download

    return snapshot_download(RERANK_MODEL, revision=RERANK_MODEL_REVISION,
                             allow_patterns=["*.json", "*.safetensors", "*.model"])


def model_error(model: str, revision: str | None, exc: Exception) -> str:
    pinned = f" at revision {revision[:12]}" if revision else ""
    return (f"Could not load the model {model}{pinned} ({type(exc).__name__}). "
            "The first run downloads it from huggingface.co and needs internet access.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the search index from the Hypercare Pack.")
    ap.add_argument("--rebuild", action="store_true", help="drop the existing collection first")
    args = ap.parse_args()

    documents = list(user_facing_documents().values())
    if not documents:
        print(f"No user-facing entries in {CORPUS_DIR} (see README).", file=sys.stderr)
        return 1
    print(
        f"Pack {CORPUS_DIR}: {len(load_documents())} entries, "
        f"{len(documents)} user-facing to index.",
        file=sys.stderr,
    )

    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    existing = {c.name if hasattr(c, "name") else c for c in client.list_collections()}
    if COLLECTION_NAME in existing and not args.rebuild:
        print(
            f"Index '{COLLECTION_NAME}' already exists, use --rebuild to start over.",
            file=sys.stderr,
        )
        return 1

    # load the model first so a failed download leaves the old index intact
    device = resolve_device(EMBED_DEVICE)
    print(f"Loading embedding model {EMBED_MODEL_NAME} ({device}) ...", file=sys.stderr)
    try:
        embed_model = get_embed_model()
    except Exception as exc:  # download blocked, offline, wrong revision
        print(model_error(EMBED_MODEL_NAME, EMBED_MODEL_REVISION, exc), file=sys.stderr)
        return 2

    if COLLECTION_NAME in existing:
        client.delete_collection(COLLECTION_NAME)
        print(f"Index '{COLLECTION_NAME}' dropped.", file=sys.stderr)
    collection = client.create_collection(COLLECTION_NAME, metadata={"hnsw:space": "cosine"})
    nodes = build_nodes(documents)

    t0 = time.perf_counter()
    storage_context = StorageContext.from_defaults(
        vector_store=ChromaVectorStore(chroma_collection=collection)
    )
    # not from_documents, which would re-chunk the entries
    VectorStoreIndex(
        nodes,
        storage_context=storage_context,
        embed_model=embed_model,
        show_progress=True,
    )
    dt = time.perf_counter() - t0

    print(
        f"Done: {collection.count()} vectors in '{COLLECTION_NAME}' "
        f"({CHROMA_PATH}) in {dt/60:.1f} min.",
        file=sys.stderr,
    )
    if RERANK_ENABLED:
        # fetch it now so the first question doesn't wait for a download
        print(f"Downloading the reranker {RERANK_MODEL} ...", file=sys.stderr)
        try:
            reranker_files()
        except Exception as exc:
            print(model_error(RERANK_MODEL, RERANK_MODEL_REVISION, exc), file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
