# Checks the model's reply: answer with valid sources, hand-over or out of scope.
from __future__ import annotations

import re
from dataclasses import dataclass, field

from rag.documents import Document

ENTRY_ID_RE = re.compile(r"\b(?:WG|AN|KP|KO|PL)-\d{2}(?:-INT)?\b")
SOURCES_LINE_RE = re.compile(
    r"^\s*\**\s*(?:sources?|quellen?)\s*\**\s*:\s*\**(.*)$", re.IGNORECASE
)
HANDOVER_LINE_RE = re.compile(r"^\W*handover\W*$", re.IGNORECASE)
OUT_OF_SCOPE_LINE_RE = re.compile(r"^\W*out[_ ]of[_ ]scope\W*$", re.IGNORECASE)

STATUS_EN = {"offen": "open", "gelöst": "solved"}


@dataclass(frozen=True)
class Reply:
    kind: str                      # "answer", "handover" or "out_of_scope"
    text: str                      # answer text without the sources line
    sources: list[str] = field(default_factory=list)   # valid cited entry IDs
    rejected: list[str] = field(default_factory=list)  # cited IDs not in the context
    reason: str = ""               # why it is a hand-over


def parse_reply(raw: str, context_ids: list[str]) -> Reply:
    """Classify a raw model reply as answer, handover or out_of_scope.

    Cited IDs come from the last "Sources:" line, else from the text. Only IDs in
    context_ids count; an answer without a valid source becomes a handover.
    """
    lines = raw.strip().splitlines()
    # wins even if the model also wrote an answer
    if any(OUT_OF_SCOPE_LINE_RE.match(line) for line in lines):
        return Reply(kind="out_of_scope", text="", reason="not a question about the IT systems")
    if not lines or any(HANDOVER_LINE_RE.match(line) for line in lines):
        return Reply(kind="handover", text="", reason="the model found no answer in the pack")

    sources_idx = next(
        (i for i in range(len(lines) - 1, -1, -1) if SOURCES_LINE_RE.match(lines[i])), None
    )
    if sources_idx is not None:
        cited = ENTRY_ID_RE.findall(SOURCES_LINE_RE.match(lines[sources_idx]).group(1))
        body = "\n".join(lines[:sources_idx] + lines[sources_idx + 1:]).strip()
    else:
        cited = ENTRY_ID_RE.findall(raw)
        body = raw.strip()

    unique = list(dict.fromkeys(cited))
    valid = [sid for sid in unique if sid in context_ids]
    rejected = [sid for sid in unique if sid not in context_ids]
    if not valid:
        return Reply(kind="handover", text="", rejected=rejected,
                     reason="the answer named no entry it was given")
    return Reply(kind="answer", text=body, sources=valid, rejected=rejected)


def source_note(doc: Document) -> str:
    """'known problem, open' for known-problem entries, '' otherwise."""
    if doc.metadata.get("section") != "Bekannte Probleme":
        return ""
    status = STATUS_EN.get(doc.metadata.get("status", ""), doc.metadata.get("status", ""))
    return f"known problem, {status}" if status else "known problem"
