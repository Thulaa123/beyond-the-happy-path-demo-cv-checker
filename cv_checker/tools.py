"""Three small tools. They only read. The model never sets the score."""
import io
import json
import re
from pathlib import Path

from google.adk.tools import ToolContext
from pypdf import PdfReader

from .scoring import score

DATA = json.loads(Path(__file__).with_name("samples.json").read_text())
CVS, JOBS = DATA["cvs"], DATA["jobs"]
MAX_CHARS, MAX_BYTES, MAX_PAGES = 20_000, 5_000_000, 6


class NoCV(Exception):
    """A message the student can act on."""


def _read_pdf(data):
    if len(data) > MAX_BYTES:
        raise NoCV("The PDF is over 5 MB. Export a smaller one.")
    try:
        pages = PdfReader(io.BytesIO(data)).pages
        text = "\n".join(p.extract_text() or "" for p in pages[:MAX_PAGES])
        count = len(pages)
    except Exception as e:
        raise NoCV("The PDF could not be opened. Is it locked? Export it again.") from e
    if len(text.split()) < 20:
        raise NoCV("The PDF has no readable text. It may be a scan or a picture. Export it from Word or Google Docs.")
    return text, count


def _load(cv, ctx):
    """Return (text, pages) for a sample ID, or for the CV that the student attached or pasted."""
    key = cv.strip().upper()
    if re.fullmatch(r"CV\d+", key):
        if key not in CVS:
            raise NoCV(f"There is no sample {key}. Samples: {', '.join(CVS)}.")
        return CVS[key], 1
    parts = (ctx.user_content.parts if ctx.user_content else None) or []
    new = None
    for part in parts:
        if part.inline_data and part.inline_data.mime_type == "application/pdf":
            new = _read_pdf(part.inline_data.data)
    if not new:
        pasted = "\n".join(p.text for p in parts if p.text)
        if len(pasted.split()) >= 60:
            new = pasted, 1
    if new:  # keep it for the next question in this chat
        ctx.state["cv"] = {"text": new[0][:MAX_CHARS], "pages": new[1]}
    saved = ctx.state.get("cv")
    if not saved:
        raise NoCV("No CV yet. Attach a PDF, paste the full text, or use a sample such as CV01.")
    return saved["text"], saved["pages"]


def score_cv(cv: str, tool_context: ToolContext) -> dict:
    """Score a CV out of 100 with fixed rules and list what to fix. Read only.

    Args:
        cv: "mine" for the CV that the student attached or pasted, or a sample ID such as "CV01".
    """
    try:
        text, pages = _load(cv, tool_context)
    except NoCV as e:
        return {"found": False, "error": str(e)}
    return {"found": True, **score(text, pages)}


def get_cv(cv: str, tool_context: ToolContext) -> dict:
    """Read the text of a CV, for example to rewrite a line. Read only.

    Args:
        cv: "mine" for the CV that the student attached or pasted, or a sample ID such as "CV01".
    """
    try:
        return {"found": True, "cv_text": _load(cv, tool_context)[0]}
    except NoCV as e:
        return {"found": False, "error": str(e)}


def match_job(cv: str, job: str, tool_context: ToolContext) -> dict:
    """Check which skills for a job are written in a CV. Read only.

    Args:
        cv: "mine" for the CV that the student attached or pasted, or a sample ID such as "CV01".
        job: "JOB01" (Software Engineering Intern), "JOB02" (Data Intern), or the skills from
            the student's own job advert, separated by commas, for example "Python, Git, Docker".
    """
    try:
        text, _ = _load(cv, tool_context)
    except NoCV as e:
        return {"found": False, "error": str(e)}
    key = job.strip().upper()
    if re.fullmatch(r"JOB\d+", key) and key not in JOBS:
        return {"found": False, "error": f"There is no {key}. Sample jobs: {', '.join(JOBS)}."}
    skills = JOBS[key]["skills"] if key in JOBS else [s.strip() for s in job.split(",") if s.strip()][:20]
    has = [s for s in skills if re.search(rf"(?<!\w){re.escape(s)}(?!\w)", text, re.I)]
    return {"found": True, "job": JOBS[key]["title"] if key in JOBS else "your job advert",
            "skills_in_cv": has, "skills_not_in_cv": [s for s in skills if s not in has]}
