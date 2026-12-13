# Reads the pack entry by entry, with its metadata and visibility label.
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from rag.config import ALLOWED_VISIBILITY, CORPUS_DIR

# Same patterns as the pack's tools/pack_check.py. An entry starts like this, with middle
# dots (U+00B7) as separators:
#   ## KP-02 . Drucker fehlen in der Citrix-Sitzung
#   **Aktualisiert:** Tag 3 (Mi), 09:10 . **Sichtbarkeit:** nutzerseitig . **Status:** offen
HEADING_RE = re.compile(r"^## ([A-Z]{2}-\d{2}(?:-INT)?) · (.+)$")
META_RE = re.compile(r"\*\*([^*:]+):\*\* ([^·]+?)(?= ·|$)")

VISIBILITY_LABELS = {"nutzerseitig", "intern", "vertraulich"}

SECTIONS = {
    "WG": "Was hat sich geändert",
    "AN": "Anleitungen",
    "KP": "Bekannte Probleme",
    "KO": "Kontakte",
    "PL": "Programmliste",
}

META_KEYS = {
    "Aktualisiert": "updated",
    "Art": "kind",
    "Status": "status",
    "Seit": "since",
    "Gelöst": "solved",
    "Betrifft": "affects",
}


@dataclass(frozen=True)
class Document:
    source_id: str
    title: str
    # metadata line + body; the model needs status and date to prefer the newer entry
    text: str
    # title + body only: the metadata line is near-identical everywhere and just adds noise
    search_text: str
    visibility: str
    metadata: dict = field(default_factory=dict)


def _parse_file(path: Path) -> list[Document]:
    entries: list[dict] = []
    current: dict | None = None

    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        heading = HEADING_RE.match(line)
        if heading:
            current = {"id": heading.group(1), "title": heading.group(2).strip(),
                       "meta_line": "", "meta": {}, "body": [], "line": line_no}
            entries.append(current)
            continue
        # strict, otherwise a bad heading silently merges two entries
        if line.startswith("## "):
            raise ValueError(
                f"{path.name}:{line_no}: heading does not match '## <ID> · <Titel>': {line[:60]!r}"
            )
        if current is None:
            if line.strip():
                raise ValueError(f"{path.name}:{line_no}: text before the first entry")
            continue
        if line.startswith("**") and not current["meta_line"]:
            # first bold line after the heading is the metadata
            current["meta_line"] = line.strip()
            current["meta"] = {k.strip(): v.strip() for k, v in META_RE.findall(line)}
        else:
            current["body"].append(line)

    documents = []
    for e in entries:
        visibility = e["meta"].get("Sichtbarkeit", "")
        if visibility not in VISIBILITY_LABELS:
            raise ValueError(
                f"{path.name}:{e['line']}: {e['id']} has no valid 'Sichtbarkeit' "
                f"(expected one of {sorted(VISIBILITY_LABELS)})"
            )
        body = "\n".join(e["body"]).strip()
        metadata = {"file": path.name, "section": SECTIONS.get(e["id"][:2], "")}
        for german, english in META_KEYS.items():
            if german in e["meta"]:
                metadata[english] = e["meta"][german]
        documents.append(
            Document(
                source_id=e["id"],
                title=f"{e['id']} · {e['title']}",
                text=f"{e['meta_line']}\n{body}".strip(),
                search_text=f"{e['title']}\n{body}",
                visibility=visibility,
                metadata=metadata,
            )
        )
    return documents


@lru_cache(maxsize=8)
def load_documents(directory: Path | None = None) -> dict[str, Document]:
    """All entries by ID, regardless of visibility. Use user_facing_documents() for
    anything that can reach the model."""
    directory = Path(directory or CORPUS_DIR)
    files = sorted(p for p in directory.glob("*.md") if not p.name.startswith("."))
    if not files:
        raise FileNotFoundError(
            f"No pack files (*.md) in {directory}. Set RAG_CORPUS_DIR to a Hypercare "
            "Pack folder, e.g. ../Hypercare_Pack_B_v2.0/pack_b_v2"
        )

    docs: dict[str, Document] = {}
    for path in files:
        for doc in _parse_file(path):
            if doc.source_id in docs:
                raise ValueError(f"Duplicate entry ID {doc.source_id} ({path.name})")
            docs[doc.source_id] = doc
    return docs


def is_allowed(doc: Document) -> bool:
    return doc.visibility in ALLOWED_VISIBILITY


def user_facing_documents(directory: Path | None = None) -> dict[str, Document]:
    return {sid: d for sid, d in load_documents(directory).items() if is_allowed(d)}
