"""Checks the two locks of the web page. Needs: pip install -r ui/requirements.txt"""
import importlib.util
import io
import urllib.error
from pathlib import Path

import pytest

pytest.importorskip("flask")
FILE = Path(__file__).parent.parent / "ui" / "app.py"
CODE = {"X-Access-Code": "a-long-test-code"}


def load(monkeypatch, **env):
    for name in ("K_SERVICE", "ACCESS_CODE", "MAX_QUESTIONS"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    spec = importlib.util.spec_from_file_location("ui_app", FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_it_refuses_to_run_in_the_cloud_without_a_code(monkeypatch):
    with pytest.raises(SystemExit):
        load(monkeypatch, K_SERVICE="x")


def test_only_the_right_code_opens_it(monkeypatch):
    ui = load(monkeypatch, ACCESS_CODE=CODE["X-Access-Code"])
    monkeypatch.setattr(ui, "call_agent", lambda path, body=None: ["cv_checker"])
    web = ui.app.test_client()
    assert web.get("/").status_code == 200
    assert web.get("/api/status").status_code == 401
    assert web.post("/api/ask", headers={"X-Access-Code": "wrong"}).status_code == 401
    assert web.get("/api/status", headers=CODE).json["connected"] is True


def test_a_403_from_the_agent_is_explained(monkeypatch):
    ui = load(monkeypatch, ACCESS_CODE=CODE["X-Access-Code"])

    def no(*_):
        raise urllib.error.HTTPError("u", 403, "no", {}, None)

    monkeypatch.setattr(ui, "call_agent", no)
    web = ui.app.test_client()
    assert web.get("/api/status", headers=CODE).json["connected"] is False
    assert "Connect this page" in web.post("/api/ask", data={"question": "hi"}, headers=CODE).json["error"]


def test_only_pdfs_and_a_limited_number_of_questions(monkeypatch):
    ui = load(monkeypatch, MAX_QUESTIONS="1")
    answer = [{"content": {"parts": [{"text": "Hello"}]}}]
    monkeypatch.setattr(ui, "call_agent", lambda path, body=None: answer)
    web = ui.app.test_client()
    assert web.post("/api/ask", data={"cv": (io.BytesIO(b"hello"), "a.pdf")}).status_code == 400
    assert web.post("/api/ask", data={"question": "hi"}).json["reply"] == "Hello"
    assert web.post("/api/ask", data={"question": "hi"}).status_code == 429
