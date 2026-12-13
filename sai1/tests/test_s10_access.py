# S10 sign-in and health check.
from __future__ import annotations

import threading
import time

import pytest
from conftest import TMP

PASSWORD = "correct horse battery staple"
QUESTION = {"question": "Drucker fehlt"}


@pytest.fixture
def locked(monkeypatch):
    import app

    monkeypatch.setattr(app, "ACCESS_PASSWORD", PASSWORD)
    monkeypatch.setattr(app, "TEAM_PASSWORD", "team")


@pytest.fixture
def browser():
    from fastapi.testclient import TestClient

    import app

    # https, because the cookie is Secure and is not sent back over http
    with TestClient(app.app, base_url="https://testserver") as client:
        yield client


def calls(browser) -> dict[str, int]:
    return {
        "ask": browser.post("/api/ask", json=QUESTION).status_code,
        "handover": browser.post("/api/handover", json=QUESTION).status_code,
        "issues": browser.post("/api/issues", json={"password": "team"}).status_code,
        "feedback": browser.post("/api/feedback", json={"id": "x", "helpful": True}).status_code,
    }


def test_signed_out_gets_nothing(locked, browser, monkeypatch):
    from rag import pipeline

    searched = []
    monkeypatch.setattr(pipeline, "retrieve_sources", lambda q, **kw: searched.append(q) or [])

    res = browser.post("/api/ask", json=QUESTION)
    assert res.status_code == 401 and res.json() == {"ok": False, "kind": "signed_out"}
    assert set(calls(browser).values()) == {401}
    assert browser.post("/api/nothing", json={}).status_code == 401
    assert not searched
    for name in ("answers.jsonl", "feedback.jsonl", "issues.jsonl"):
        assert not (TMP / name).exists()

    assert browser.get("/").status_code == 200
    assert browser.get("/api/health").json() == {"ok": True}
    assert browser.get("/api/state").json()["access"] == "locked"


def test_sign_in(locked, browser, fake_llm, fake_retrieval):
    fake_retrieval(["KP-02"])
    fake_llm(["Abmelden und neu anmelden.\nSources: KP-02"])

    res = browser.post("/api/login", json={"password": PASSWORD})
    assert res.status_code == 200
    cookie = res.headers["set-cookie"].lower()
    for part in ("floorwalker_access=", "httponly", "secure", "samesite=strict",
                 f"max-age={30 * 24 * 3600}"):
        assert part in cookie
    assert PASSWORD not in res.headers["set-cookie"]

    assert browser.get("/api/state").json()["access"] == "open"
    reply = browser.post("/api/ask", json=QUESTION).json()
    assert reply["kind"] == "answer"
    assert browser.post("/api/issues", json={"password": "team"}).status_code == 200
    assert browser.post("/api/feedback", json={"id": reply["id"], "helpful": True}).json()["ok"]


@pytest.mark.parametrize("password", ["wrong", "", "Grüezi", PASSWORD + " "])
def test_wrong_password(locked, browser, password):
    res = browser.post("/api/login", json={"password": password})
    assert res.status_code == 401 and "set-cookie" not in res.headers
    assert browser.post("/api/ask", json=QUESTION).status_code == 401


def test_bad_cookies(locked, browser, monkeypatch):
    import app

    def state(value: str) -> str:
        # bytes, so a cookie with non-ASCII letters reaches the app as a browser sends it
        header = {"cookie": f"floorwalker_access={value}".encode()}
        access = browser.get("/api/state", headers=header).json()["access"]
        refused = browser.post("/api/ask", json=QUESTION, headers=header).status_code == 401
        assert refused == (access == "locked")
        return access

    now = int(time.time())
    valid = app.access_token(now + 3600, PASSWORD)
    for value in [
        app.access_token(now - 1, PASSWORD),                       # expired
        app.access_token(now + 3600, "an earlier password"),
        valid[:-1] + ("1" if valid.endswith("0") else "0"),        # changed
        f"{now + 7200}{valid[valid.index('.'):]}",                 # later expiry
        f"{now + 3600}.",
        "²³.abc",
        "Grüezi",
        "",
    ]:
        assert state(value) == "locked", value

    assert state(valid) == "open"
    monkeypatch.setattr(app, "ACCESS_PASSWORD", "a new password")
    assert state(valid) == "locked"


def test_no_password_no_sign_in(browser, monkeypatch):
    import app

    monkeypatch.setattr(app, "ACCESS_PASSWORD", "")
    monkeypatch.setattr(app, "TEAM_PASSWORD", "team")
    assert 401 not in calls(browser).values()
    assert browser.get("/api/state").json()["access"] == "off"
    assert browser.post("/api/login", json={"password": "x"}).status_code == 404


def test_health_loads_nothing(locked, browser, monkeypatch):
    from rag import pipeline

    def no_load():
        raise AssertionError("health check loaded the index")

    monkeypatch.setattr(pipeline, "load_index", no_load)
    res = browser.get("/api/health")
    assert res.status_code == 200 and res.json() == {"ok": True}
    assert browser.head("/api/health").status_code == 200   # wget --spider


def test_warm_up_in_background(monkeypatch, capsys):
    from fastapi.testclient import TestClient

    import app

    done = threading.Event()
    seen = []

    def search(query, **kw):
        seen.append(query)
        done.set()
        raise RuntimeError("no index")

    monkeypatch.setattr(app, "retrieve_sources", search)
    monkeypatch.setattr(app, "WARM_UP", True)
    with TestClient(app.app) as client:
        assert done.wait(5)
        assert client.get("/api/health").status_code == 200
    assert len(seen) == 1
    time.sleep(0.1)
    assert "warm-up failed: RuntimeError: no index" in capsys.readouterr().err

    monkeypatch.setattr(app, "WARM_UP", False)
    with TestClient(app.app):
        pass
    assert len(seen) == 1
