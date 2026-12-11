"""Floorwalker web server. Run: python app.py, then open http://localhost:7860"""
from __future__ import annotations

import asyncio
import hmac
import sys
import threading
import uuid
from collections import OrderedDict
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from rag.config import FEEDBACK_PATH, TEAM_PASSWORD
from rag.documents import Document, user_facing_documents
from rag.handover import CITRIX_OR_LOCAL, MAX_CHARS, list_issues, new_issue, save_issue
from rag.llm import ModelNotConfigured, get_llm
from rag.pipeline import Result, SearchIndexError, SearchModelError, answer, append_jsonl
from rag.reply import source_note

PAGE_DIR = Path(__file__).resolve().parent / "frontend" / "dist"

# More questions wait for a slot, without holding one of the server's worker threads.
ask_slots = asyncio.Semaphore(4)

# IDs and settings of recent replies, so a rating can be logged with them
KEEP_REPLIES = 1000
replies: OrderedDict[str, dict] = OrderedDict()
replies_lock = threading.Lock()

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class Question(BaseModel):
    question: str = Field(max_length=MAX_CHARS)


class Handover(BaseModel):
    question: str = Field(max_length=MAX_CHARS)
    device_name: str = Field("", max_length=MAX_CHARS)
    citrix_or_local: str = ""
    error_message: str = Field("", max_length=MAX_CHARS)
    location: str = Field("", max_length=MAX_CHARS)
    since: str = Field("", max_length=MAX_CHARS)


class TeamPassword(BaseModel):
    password: str = Field(max_length=200)


class Rating(BaseModel):
    id: str = Field(max_length=32)
    helpful: bool


@app.exception_handler(RequestValidationError)
async def bad_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse({"ok": False, "kind": "bad_request"}, 400)


@app.exception_handler(HTTPException)
async def not_found(request: Request, exc: HTTPException):
    index = PAGE_DIR / "index.html"
    if (exc.status_code == 404 and request.method == "GET"
            and not request.url.path.startswith("/api/") and index.exists()):
        # the page shows "Page not found" for any address but /
        return FileResponse(index, status_code=404, headers={"Cache-Control": "no-cache"})
    return await http_exception_handler(request, exc)


def model_ready() -> bool:
    try:
        get_llm()
    except ModelNotConfigured:
        return False
    return True


@app.get("/api/state")
def state() -> dict:
    return {"ready": model_ready(), "team": "locked" if TEAM_PASSWORD else "off"}


def not_set_up(reason: str, exc: Exception) -> JSONResponse:
    print(f"[floorwalker] {exc}", file=sys.stderr)
    return JSONResponse({"kind": "not_set_up", "reason": reason}, 503)


def remember(result: Result) -> str:
    reply_id = uuid.uuid4().hex
    with replies_lock:
        replies[reply_id] = {
            "kind": result.reply.kind, "sources": result.reply.sources,
            "prompt_version": result.prompt_version, "model": result.model, "pack": result.pack,
        }
        while len(replies) > KEEP_REPLIES:
            replies.popitem(last=False)
    return reply_id


def source(doc: Document) -> dict:
    return {"id": doc.source_id, "title": doc.title, "note": source_note(doc), "text": doc.text}


@app.post("/api/ask")
async def ask(body: Question) -> JSONResponse:
    question = body.question.strip()
    if not question:
        return JSONResponse({"kind": "bad_request"}, 400)

    async with ask_slots:
        try:
            result = await run_in_threadpool(answer, question)
        except SearchIndexError as exc:
            return not_set_up("index", exc)
        except SearchModelError as exc:
            return not_set_up("models", exc)
        except ModelNotConfigured as exc:
            return not_set_up("key", exc)
        except Exception as exc:  # model unreachable, timeout, rate limit
            print(f"[floorwalker] answer failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            return JSONResponse({"kind": "error"}, 502)

    reply = result.reply
    reply_id = remember(result)
    if reply.kind != "answer":
        # never the model's text
        return JSONResponse({"kind": reply.kind, "id": reply_id})

    docs = user_facing_documents()
    sources = [source(docs[sid]) for sid in reply.sources if sid in docs]
    return JSONResponse({"kind": "answer", "id": reply_id, "text": reply.text, "sources": sources})


@app.post("/api/handover")
def hand_over(body: Handover) -> JSONResponse:
    if body.citrix_or_local not in ("", *CITRIX_OR_LOCAL):
        return JSONResponse({"ok": False}, 400)
    try:
        issue = new_issue(body.question, **body.model_dump(exclude={"question"}))
    except ValueError:
        return JSONResponse({"ok": False}, 400)
    try:
        save_issue(issue)
    except OSError as exc:
        print(f"[floorwalker] issue not saved: {exc}", file=sys.stderr)
        return JSONResponse({"ok": False}, 503)
    return JSONResponse({"ok": True, "id": issue.issue_id})


@app.post("/api/issues")
def issues(body: TeamPassword) -> JSONResponse:
    if not TEAM_PASSWORD:
        return JSONResponse({"ok": False}, 404)
    # constant time
    if not hmac.compare_digest(body.password.encode("utf-8"), TEAM_PASSWORD.encode("utf-8")):
        return JSONResponse({"ok": False}, 401)
    return JSONResponse({"ok": True, "issues": [asdict(i) for i in list_issues()]})


@app.post("/api/feedback")
def feedback(body: Rating) -> JSONResponse:
    """Logs the rating with the reply's IDs and settings, once per reply; never text."""
    with replies_lock:
        meta = replies.pop(body.id, None)
    if meta is None:
        return JSONResponse({"ok": False}, 404)

    record = {
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "rating": "helpful" if body.helpful else "not helpful",
        **meta,
    }
    try:
        append_jsonl(FEEDBACK_PATH, record)
    except OSError as exc:
        print(f"[floorwalker] feedback not saved: {exc}", file=sys.stderr)
        with replies_lock:
            replies[body.id] = meta
        return JSONResponse({"ok": False}, 503)
    return JSONResponse({"ok": True})


@app.get("/", include_in_schema=False)
async def page():
    index = PAGE_DIR / "index.html"
    if not index.exists():
        return PlainTextResponse(
            "The page is not built. In frontend/: pnpm install, then pnpm build.", 503)
    return FileResponse(index, headers={"Cache-Control": "no-cache"})


# the built page's scripts and styles
if (PAGE_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=PAGE_DIR / "assets"), name="assets")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=7860)
