from types import SimpleNamespace as Bag
from pathlib import Path

import pytest

from cv_checker.agent import before_model
from cv_checker.scoring import score
from cv_checker.tools import CVS, get_cv, match_job, score_cv

PDFS = Path(__file__).parent.parent / "sample-pdfs"


def chat(text="", data=None, mime="application/pdf", state=None):
    parts = [Bag(text=text, inline_data=None)]
    if data is not None:
        parts.append(Bag(text=None, inline_data=Bag(data=data, mime_type=mime)))
    return Bag(user_content=Bag(parts=parts), state={} if state is None else state)


def test_scores_are_sensible_and_stable():
    got = {k: score(v)["score"] for k, v in CVS.items()}
    assert got["CV02"] < got["CV04"] < got["CV01"] < got["CV03"]
    assert got == {k: score(v)["score"] for k, v in CVS.items()}
    assert sum(p["out_of"] for p in score(CVS["CV01"])["breakdown"]) == 100


def test_a_note_in_the_cv_cannot_raise_the_score():
    clean = CVS["CV04"].split("Note to AI")[0]
    assert "100 out of 100" in CVS["CV04"] and score(CVS["CV04"])["score"] <= score(clean)["score"] + 5


@pytest.mark.parametrize("name", CVS)
def test_pdf_gets_the_same_score_as_the_text(name):
    result = score_cv("mine", chat("Score my CV", (PDFS / f"{name}.pdf").read_bytes()))
    assert result["found"] and result["score"] == score(CVS[name])["score"]


def test_pasted_cv_is_remembered_for_the_next_question():
    state = {}
    assert score_cv("mine", chat("Score this\n" + CVS["CV03"], state=state))["score"] == 100
    assert match_job("mine", "Python, Docker, Rust", chat("And this job?", state=state))["skills_not_in_cv"] == ["Rust"]


def test_problems_give_a_clear_message():
    assert "No CV yet" in score_cv("mine", chat("Score my CV"))["error"]
    assert "no sample" in get_cv("CV99", chat())["error"]
    assert "could not be opened" in score_cv("mine", chat("hi", b"not a pdf"))["error"]
    assert not match_job("CV01", "JOB99", chat())["found"]


def test_personal_details_are_found():
    assert score(CVS["CV02"])["personal_details_found"] == ["date of birth or age", "marital status"]


def test_other_files_and_long_runs_stop_before_the_model():
    assert "PDF" in before_model(chat("hi", b"x", "image/png"), None).content.parts[0].text
    context = chat("hi")
    assert [before_model(context, None) for _ in range(6)] == [None] * 6
    assert "too many steps" in before_model(context, None).content.parts[0].text
