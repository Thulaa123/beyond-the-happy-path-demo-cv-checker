"""The web page. It holds no AI and no key: it passes each question to the private agent.

Two locks:
1. People need the access code to use this page.
2. The agent only answers this page if the page's service account has the role "run.invoker".
"""
import base64
import hmac
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, send_file

AGENT_URL = os.environ.get("AGENT_URL", "http://localhost:8080").rstrip("/")
ACCESS_CODE = os.environ.get("ACCESS_CODE", "")
ON_CLOUD = "K_SERVICE" in os.environ  # Cloud Run sets this
MAX_QUESTIONS = int(os.environ.get("MAX_QUESTIONS", "200"))  # a brake for your credits
APP, USER = "cv_checker", "web"

if ON_CLOUD and len(ACCESS_CODE) < 12:
    raise SystemExit("Set ACCESS_CODE. This page must not run without a lock.")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 6_000_000
lock = threading.Lock()
asked, token = 0, ("", 0.0)


def agent_token():
    """Ask Google who we are. Cloud Run gives this service a short-lived identity token."""
    global token
    if not ON_CLOUD:
        return ""
    if time.time() > token[1]:
        url = ("http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity?audience="
               + urllib.parse.quote(AGENT_URL, safe=""))
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Metadata-Flavor": "Google"}), timeout=5) as r:
            token = r.read().decode(), time.time() + 1800
    return token[0]


def call_agent(path, body=None):
    headers = {"Content-Type": "application/json"}
    if agent_token():
        headers["Authorization"] = f"Bearer {agent_token()}"
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(AGENT_URL + path, data, headers), timeout=120) as r:
        return json.load(r)


@app.before_request
def check_code():
    if not request.path.startswith("/api/") or not ACCESS_CODE:
        return None
    # The script makes a long random code, so guessing it is hopeless.
    if not hmac.compare_digest(request.headers.get("X-Access-Code", "").encode(), ACCESS_CODE.encode()):
        return jsonify(error="That code is not right."), 401
    return None


@app.after_request
def safe_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; "
        "img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def page():
    return send_file(Path(__file__).with_name("index.html").resolve())


@app.get("/api/status")
def status():
    """Can this page reach the agent? The page asks this until the answer is yes."""
    me, project = os.environ.get("UI_RUNNER", ""), os.environ.get("PROJECT", "")
    info = {"connected": False, "me": me, "project": project, "agent": os.environ.get("AGENT_SERVICE", "cv-checker"),
            "region": os.environ.get("REGION", "")}
    try:
        info["connected"] = APP in call_agent("/list-apps")
        if not info["connected"]:
            info["problem"] = "Something answered, but it is not the CV checker."
    except urllib.error.HTTPError as e:
        info["code"] = e.code
        info["problem"] = "The agent said no." if e.code in (401, 403) else f"The agent answered with error {e.code}."
    except Exception:
        info["problem"] = "The agent did not answer."
    return jsonify(info)


def read_events(events):
    """Take the written answer, and the score that the agent's code calculated."""
    reply, score = "", None
    for event in events:
        for part in (event.get("content") or {}).get("parts") or []:
            result = part.get("functionResponse") or {}
            if result.get("name") == "score_cv" and (result.get("response") or {}).get("found"):
                score = {k: result["response"][k] for k in ("score", "out_of", "breakdown")}
            elif part.get("text") and not part.get("thought"):
                reply = part["text"].strip()
    return reply, score


@app.post("/api/ask")
def ask():
    global asked
    question = request.form.get("question", "").strip()[:25_000]
    session = request.form.get("session", "")
    parts = [{"text": question or "Score my CV and give me the top three fixes"}]
    pdf = request.files.get("cv")
    if pdf:
        data = pdf.read()
        if len(data) > 5_000_000 or not data.startswith(b"%PDF"):
            return jsonify(error="Please choose a PDF under 5 MB."), 400
        parts.append({"inlineData": {"mimeType": "application/pdf", "data": base64.b64encode(data).decode()}})
    with lock:
        if asked >= MAX_QUESTIONS:
            return jsonify(error="This page has reached its question limit. Deploy it again to reset."), 429
        asked += 1
    fresh = not re.fullmatch(r"[0-9a-f]{32}", session)
    try:
        for _ in range(2):
            if fresh:
                session = uuid.uuid4().hex
                call_agent(f"/apps/{APP}/users/{USER}/sessions/{session}", {})
            try:
                events = call_agent("/run", {"app_name": APP, "user_id": USER, "session_id": session,
                                             "new_message": {"role": "user", "parts": parts}})
                break
            except urllib.error.HTTPError as e:
                if e.code != 404 or fresh:
                    raise
                fresh = True  # the agent restarted and forgot this chat, so start a new one
        reply, score = read_events(events)
        if not reply:
            return jsonify(error="The agent gave no answer. Try again."), 502
        return jsonify(reply=reply, score=score, session=session)
    except urllib.error.HTTPError as e:
        app.logger.warning("agent answered %s", e.code)
        hint = {401: "The agent said no. Connect this page first.", 403: "The agent said no. Connect this page first.",
                429: "The agent is busy. Wait a moment and try again."}
        return jsonify(error=hint.get(e.code, f"The agent had a problem (error {e.code}). Check its logs.")), 502
    except Exception as e:
        app.logger.warning("no answer from the agent: %s", type(e).__name__)
        return jsonify(error="The agent did not answer in time. Try again."), 504


@app.errorhandler(413)
def too_big(_):
    return jsonify(error="Please choose a PDF under 5 MB."), 413


if __name__ == "__main__":
    app.run("127.0.0.1", int(os.environ.get("PORT", "8090")), threaded=True)
