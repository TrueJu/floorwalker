"""Floorwalker web server. Run: python app.py, then open http://localhost:7860"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import sys
import threading
import time
import uuid
from collections import OrderedDict
from contextlib import asynccontextmanager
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

from rag.config import ACCESS_PASSWORD, FEEDBACK_PATH, TEAM_PASSWORD, WARM_UP
from rag.documents import Document, user_facing_documents
from rag.handover import CITRIX_OR_LOCAL, MAX_CHARS, list_issues, new_issue, save_issue
from rag.llm import ModelNotConfigured, get_llm
from rag.pipeline import (
    Result,
    SearchIndexError,
    SearchModelError,
    answer,
    append_jsonl,
    retrieve_sources,
)
from rag.reply import source_note

PAGE_DIR = Path(__file__).resolve().parent / "frontend" / "dist"

# More questions wait for a slot, without holding one of the server's worker threads.
ask_slots = asyncio.Semaphore(4)

# IDs and settings of recent replies, so a rating can be logged with them
KEEP_REPLIES = 1000
replies: OrderedDict[str, dict] = OrderedDict()
replies_lock = threading.Lock()

# Sign-in (RAG_ACCESS_PASSWORD): a cookie with its expiry, signed with the password
ACCESS_COOKIE = "floorwalker_access"
ACCESS_DAYS = 30
OPEN_PATHS = {"/api/health", "/api/state", "/api/login"}


def warm_up() -> None:
    try:
        retrieve_sources("Drucker")
    except Exception as exc:  # the first question reports it to the user
        print(f"[floorwalker] warm-up failed: {type(exc).__name__}: {exc}", file=sys.stderr)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if WARM_UP:
        threading.Thread(target=warm_up, daemon=True).start()
    yield


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)


class Question(BaseModel):
    question: str = Field(max_length=MAX_CHARS)


class Handover(BaseModel):
    question: str = Field(max_length=MAX_CHARS)
    device_name: str = Field("", max_length=MAX_CHARS)
    citrix_or_local: str = ""
    error_message: str = Field("", max_length=MAX_CHARS)
    location: str = Field("", max_length=MAX_CHARS)
    since: str = Field("", max_length=MAX_CHARS)


class Password(BaseModel):
    password: str = Field(max_length=200)


class Rating(BaseModel):
    id: str = Field(max_length=32)
    helpful: bool


def access_token(expires: int, password: str) -> str:
    mac = hmac.new(password.encode("utf-8"), f"access:{expires}".encode(), hashlib.sha256)
    return f"{expires}.{mac.hexdigest()}"


def signed_in(request: Request) -> bool:
    if not ACCESS_PASSWORD:
        return True
    cookie = request.cookies.get(ACCESS_COOKIE, "")
    expires = cookie.partition(".")[0]
    if not (expires.isascii() and expires.isdigit()) or int(expires) < time.time():
        return False
    expected = access_token(int(expires), ACCESS_PASSWORD)
    return hmac.compare_digest(cookie.encode("utf-8"), expected.encode("utf-8"))


# Every /api/ address needs the sign-in, also one added later, except these three.
@app.middleware("http")
async def sign_in_first(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path not in OPEN_PATHS and not signed_in(request):
        return JSONResponse({"ok": False, "kind": "signed_out"}, 401)
    return await call_next(request)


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


# HEAD too: the server's health check is wget --spider
@app.api_route("/api/health", methods=["GET", "HEAD"])
def health() -> dict:
    """For the health checks of Docker and the proxy: no sign-in, no model."""
    return {"ok": True}


@app.get("/api/state")
def state(request: Request) -> dict:
    access = "off" if not ACCESS_PASSWORD else "open" if signed_in(request) else "locked"
    return {"ready": model_ready(), "team": "locked" if TEAM_PASSWORD else "off",
            "access": access}


@app.post("/api/login")
def login(body: Password) -> JSONResponse:
    if not ACCESS_PASSWORD:
        return JSONResponse({"ok": False}, 404)
    # constant time
    if not hmac.compare_digest(body.password.encode("utf-8"), ACCESS_PASSWORD.encode("utf-8")):
        return JSONResponse({"ok": False}, 401)
    max_age = ACCESS_DAYS * 24 * 3600
    res = JSONResponse({"ok": True})
    res.set_cookie(ACCESS_COOKIE, access_token(int(time.time()) + max_age, ACCESS_PASSWORD),
                   max_age=max_age, httponly=True, secure=True, samesite="strict")
    return res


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
def issues(body: Password) -> JSONResponse:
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
