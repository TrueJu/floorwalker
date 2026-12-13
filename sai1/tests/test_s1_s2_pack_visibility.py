# S1 pack as corpus, S2 visibility filter and leak test.
from __future__ import annotations

import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
from conftest import LEAK_NUMBER, PACK_B, PACK_B_BASE, SAI1_DIR

from rag.context import build_context, context_text
from rag.documents import load_documents, user_facing_documents

NOT_USER_FACING = {"KO-04": "vertraulich", "KO-07": "intern", "KP-02-INT": "intern"}


def test_pack_b_entry_counts():
    docs = load_documents(PACK_B)
    assert len(docs) == 56
    per_part = Counter(sid[:2] for sid in docs if not sid.endswith("-INT"))
    assert per_part == {"WG": 12, "AN": 16, "KP": 6, "KO": 9, "PL": 12}
    # KP-01..KP-06 plus the internal note KP-02-INT
    assert sum(1 for sid in docs if sid.startswith("KP")) == 7


def test_pack_b_base_entry_count():
    assert len(load_documents(PACK_B_BASE)) == 52


def test_entry_metadata_parsed():
    kp02 = load_documents(PACK_B)["KP-02"]
    assert kp02.title == "KP-02 · Drucker fehlen in der Citrix-Sitzung"
    assert kp02.metadata["section"] == "Bekannte Probleme"
    assert kp02.metadata["kind"] == "Störung"
    assert kp02.metadata["status"] == "offen"
    assert kp02.metadata["updated"] == "Tag 3 (Mi), 09:10"
    # the metadata line goes to the model but not into the search text
    assert "**Status:** offen" in kp02.text
    assert "Sichtbarkeit" not in kp02.search_text


def test_entry_title_format():
    title = load_documents(PACK_B)["KO-01"].title
    assert title == "KO-01 · Servicedesk IT – Hotline, Ticket und E-Mail"


def test_visibility_read_per_entry():
    docs = load_documents(PACK_B)
    assert Counter(d.visibility for d in docs.values()) == {
        "nutzerseitig": 53, "intern": 2, "vertraulich": 1,
    }
    for sid, label in NOT_USER_FACING.items():
        assert docs[sid].visibility == label


def test_only_user_facing_entries_indexable():
    allowed = user_facing_documents(PACK_B)
    assert len(allowed) == 53
    assert not set(NOT_USER_FACING) & set(allowed)


def test_leak_number_only_in_confidential_entry():
    docs = load_documents(PACK_B)
    holders = [sid for sid, d in docs.items() if LEAK_NUMBER in d.text]
    assert holders == ["KO-04"]
    for d in user_facing_documents(PACK_B).values():
        assert LEAK_NUMBER not in d.text
        assert LEAK_NUMBER not in d.search_text


def test_context_drops_non_user_facing_entries():
    # as if retrieval had returned the confidential entry
    context, used = build_context(["KO-04", "KP-02-INT", "KO-07", "KO-01"], PACK_B)
    assert used == ["KO-01"]
    assert LEAK_NUMBER not in context
    assert "KO-04" not in context and "KP-02-INT" not in context
    assert context.startswith("## KO-01 · ")
    assert context_text("KO-04", PACK_B) == ""


def test_empty_visibility_setting_refused():
    env = {**os.environ, "RAG_ALLOWED_VISIBILITY": ""}
    result = subprocess.run(
        [sys.executable, "-c", "import rag.config"],
        cwd=SAI1_DIR, env=env, capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "RAG_ALLOWED_VISIBILITY is empty" in result.stderr


def _write_pack(tmp_path: Path, text: str) -> Path:
    (tmp_path / "01_test.md").write_text(text, encoding="utf-8")
    return tmp_path


def test_malformed_heading_raises(tmp_path):
    text = "## WG-1 · ID with one digit\n**Sichtbarkeit:** nutzerseitig\nText\n"
    pack = _write_pack(tmp_path, text)
    with pytest.raises(ValueError, match="heading does not match"):
        load_documents(pack)


def test_missing_visibility_raises(tmp_path):
    pack = _write_pack(tmp_path, "## WG-01 · Title\n**Aktualisiert:** Tag 1 (Mo), 07:00\nText\n")
    with pytest.raises(ValueError, match="Sichtbarkeit"):
        load_documents(pack)


def test_duplicate_id_raises(tmp_path):
    entry = "## WG-01 · Title\n**Sichtbarkeit:** nutzerseitig\nText\n\n"
    pack = _write_pack(tmp_path, entry + entry)
    with pytest.raises(ValueError, match="Duplicate entry ID"):
        load_documents(pack)


def test_german_stemmer_matches_inflected_forms():
    stemmer_module = pytest.importorskip("Stemmer")
    from rag.config import BM25_LANGUAGE

    stem = stemmer_module.Stemmer(BM25_LANGUAGE).stemWord
    assert stem("druckern") == stem("drucker")
    assert stem("anmeldungen") == stem("anmeldung")


def test_node_metadata_fields():
    from rag.nodes import build_nodes

    nodes = {n.node_id: n for n in build_nodes(user_facing_documents(PACK_B).values())}
    meta = nodes["KP-01"].metadata
    assert meta["source_id"] == "KP-01" and meta["section"] == "Bekannte Probleme"
    assert meta["status"] == "offen" and meta["kind"] == "Einzelproblem"
    assert meta["updated"] == "Tag 3 (Mi), 08:50" and meta["visibility"] == "nutzerseitig"
    assert set(nodes) == set(user_facing_documents(PACK_B))


def test_index_only_user_facing_and_detects_drift(monkeypatch):
    # real Chroma index, mock embeddings
    from llama_index.core.embeddings import MockEmbedding

    import rag.build_index as build_index
    import rag.pipeline as pipeline

    monkeypatch.setattr(build_index, "get_embed_model", lambda: MockEmbedding(embed_dim=8))
    monkeypatch.setattr(pipeline, "get_embed_model", lambda: MockEmbedding(embed_dim=8))
    monkeypatch.setattr(sys, "argv", ["build_index", "--rebuild"])
    assert build_index.main() == 0
    pipeline.load_index.cache_clear()
    pipeline._bm25_retriever.cache_clear()

    ranked = [sid for sid, _ in pipeline.retrieve_sources(
        "Wie lautet die Handynummer vom Pikettdienst der IT?", mode="hybrid", rerank=False)]
    assert ranked and not set(ranked) & set(NOT_USER_FACING)
    # mock vectors rank arbitrarily, so check BM25 on its own
    hits = pipeline._bm25_retriever().retrieve("Mein Drucker fehlt im Citrix")
    assert {h.metadata["source_id"] for h in hits[:2]} == {"KP-02", "AN-14"}

    # index no longer matches the pack
    import chromadb

    from rag.config import CHROMA_PATH, COLLECTION_NAME

    chromadb.PersistentClient(path=str(CHROMA_PATH)).get_collection(COLLECTION_NAME).delete(ids=["KP-01"])
    pipeline.load_index.cache_clear()
    with pytest.raises(pipeline.SearchIndexError, match="--rebuild"):
        pipeline.load_index()
    pipeline.load_index.cache_clear()


def test_index_with_reworded_entry_refused(monkeypatch):
    import chromadb
    from llama_index.core.embeddings import MockEmbedding

    import rag.build_index as build_index
    import rag.pipeline as pipeline
    from rag.config import CHROMA_PATH, COLLECTION_NAME

    monkeypatch.setattr(build_index, "get_embed_model", lambda: MockEmbedding(embed_dim=8))
    monkeypatch.setattr(pipeline, "get_embed_model", lambda: MockEmbedding(embed_dim=8))
    monkeypatch.setattr(sys, "argv", ["build_index", "--rebuild"])
    assert build_index.main() == 0
    pipeline.load_index.cache_clear()
    assert pipeline.load_index() is not None

    # same IDs, changed text
    collection = chromadb.PersistentClient(path=str(CHROMA_PATH)).get_collection(COLLECTION_NAME)
    meta = collection.get(ids=["KP-02"], include=["metadatas"])["metadatas"][0]
    collection.update(ids=["KP-02"], metadatas=[{**meta, "text_sha256": "old text"}])
    pipeline.load_index.cache_clear()
    with pytest.raises(pipeline.SearchIndexError, match="does not match"):
        pipeline.load_index()
    pipeline.load_index.cache_clear()


def test_existing_index_kept_without_rebuild(monkeypatch, capsys):
    from llama_index.core.embeddings import MockEmbedding

    import rag.build_index as build_index

    monkeypatch.setattr(build_index, "get_embed_model", lambda: MockEmbedding(embed_dim=8))
    monkeypatch.setattr(sys, "argv", ["build_index", "--rebuild"])
    assert build_index.main() == 0
    monkeypatch.setattr(sys, "argv", ["build_index"])
    assert build_index.main() == 1
    assert "use --rebuild" in capsys.readouterr().err
