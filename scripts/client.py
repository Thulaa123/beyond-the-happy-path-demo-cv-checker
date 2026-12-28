"""Tiny client for the deployed agent. Standard library only."""
import argparse
import base64
import http.cookiejar
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from urllib.parse import urlparse

APP = "cv_checker"


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()


def target():
    """Return (url, token). A localhost URL needs no token."""
    url = os.environ.get("AGENT_URL")
    if not url:
        try:
            url = sh("gcloud", "run", "services", "describe", os.environ["SERVICE"], "--region", os.environ["REGION"],
                     "--project", os.environ["PROJECT"], "--format=value(status.url)")
        except subprocess.CalledProcessError as e:
            sys.exit("Cannot find your service. Did the deployment finish?\n" + e.stderr)
    host = urlparse(url).hostname or ""
    if host in ("localhost", "127.0.0.1"):
        return url, None
    if not host.endswith(".run.app"):
        sys.exit("This client only talks to localhost or a Cloud Run address.")
    return url, sh("gcloud", "auth", "print-identity-token")


class Agent:
    """One user with one session. Keeps cookies, so session affinity can work."""

    def __init__(self, url, token):
        self.url, self.token = url.rstrip("/"), token
        self.user, self.session = "workshop", uuid.uuid4().hex
        self.http = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.started = False

    def _post(self, path, body):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(self.url + path, json.dumps(body).encode(), headers)
        with self.http.open(req, timeout=130) as r:
            return json.load(r)

    def ask(self, text, pdf=None):
        """Return (reply, list of tool names)."""
        if not self.started:
            self._post(f"/apps/{APP}/users/{self.user}/sessions/{self.session}", {})
            self.started = True
        parts = [{"text": text}]
        if pdf:
            parts.append({"inlineData": {"mimeType": "application/pdf", "data": base64.b64encode(pdf).decode()}})
        events = self._post("/run", {"app_name": APP, "user_id": self.user, "session_id": self.session,
                                     "new_message": {"role": "user", "parts": parts}})
        tools, reply = [], ""
        for event in events:
            if event.get("errorMessage"):
                raise RuntimeError(event["errorMessage"])
            for part in (event.get("content") or {}).get("parts") or []:
                if part.get("functionCall"):
                    tools.append(part["functionCall"]["name"])
                elif part.get("text") and not part.get("thought"):
                    reply = part["text"].strip()
        return reply, tools


def explain(err):
    if isinstance(err, urllib.error.HTTPError):
        hint = {401: "Get a new token.", 403: "Missing token, or you may not call this service.",
                404: "Session not found. Another instance may have answered.", 429: "Too busy. Wait and try again."}
        return f"HTTP {err.code}. {hint.get(err.code, 'Check the logs.')}"
    return f"{type(err).__name__}: {err}"


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("question", nargs="*")
    cli.add_argument("--file", help="your CV as a PDF")
    args = cli.parse_args()
    which = "my CV" if args.file else "CV01"
    question = " ".join(args.question) or f"Score {which} and give me the top three fixes"
    if args.file and not (os.path.isfile(args.file) and args.file.lower().endswith(".pdf")):
        sys.exit("--file needs a PDF that exists.")
    pdf = open(args.file, "rb").read() if args.file else None
    try:
        answer, used = Agent(*target()).ask(question, pdf)
    except Exception as e:  # show a short, useful message in the workshop
        sys.exit(explain(e))
    print("You:  ", question)
    print("Tools:", ", ".join(used) or "none")
    print("Agent:", answer)
