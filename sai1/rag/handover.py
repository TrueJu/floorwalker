# Hand-over: stores a confirmed issue for the project team and lists the issues.
from __future__ import annotations

import json
import sys
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from rag.config import HANDOVER_PATH

# the details pack entry KO-01 asks for in every report to IT, in its order
FIELDS = {
    "device_name": "Device name",
    "citrix_or_local": "Citrix or local",
    "error_message": "Exact error message",
    "location": "Location (site, ward or office)",
    "since": "Since when",
}
CITRIX_OR_LOCAL = ["Citrix", "Local", "Not sure"]
MAX_CHARS = 2000  # per field


@dataclass(frozen=True)
class Issue:
    issue_id: str
    created: str          # ISO time, UTC
    question: str
    device_name: str
    citrix_or_local: str
    error_message: str
    location: str
    since: str
    status: str = "open"  # closed outside the app


def new_issue(question: str, **fields: str) -> Issue:
    """Only the question is required. Raises ValueError for an empty question."""
    question = (question or "").strip()[:MAX_CHARS]
    if not question:
        raise ValueError("The question is empty.")
    unknown = set(fields) - set(FIELDS)
    if unknown:
        raise ValueError(f"Unknown fields: {sorted(unknown)}")

    return Issue(
        issue_id=f"HO-{uuid.uuid4().hex[:8]}",
        created=datetime.now(UTC).isoformat(timespec="seconds"),
        question=question,
        **{name: (fields.get(name) or "").strip()[:MAX_CHARS] for name in FIELDS},
    )


def save_issue(issue: Issue, path: Path | None = None) -> Path:
    path = Path(path or HANDOVER_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(issue), ensure_ascii=False) + "\n")
    return path


def list_issues(path: Path | None = None) -> list[Issue]:
    path = Path(path or HANDOVER_PATH)
    if not path.exists():
        return []

    issues = []
    for line_no, line in enumerate(path.open(encoding="utf-8"), 1):
        if not line.strip():
            continue
        try:
            issues.append(Issue(**json.loads(line)))
        except (ValueError, TypeError) as exc:  # a damaged line must not hide the others
            print(f"[floorwalker] {path.name}:{line_no} skipped: {exc}", file=sys.stderr)
    return sorted(issues, key=lambda i: i.created, reverse=True)
