"""One custom check for `adk eval`: did the agent make something up?

It fails on results that are not in the samples, such as "grew sales by 40%", and on a
score that is not the one our code calculated.
"""
import re

from google.adk.evaluation.eval_metrics import EvalStatus
from google.adk.evaluation.evaluator import EvaluationResult, PerInvocationResult

from .scoring import score
from .tools import CVS

CLAIM = re.compile(r"\d+(?:\.\d+)?\s?%|\d+\+|\$\s?\d+")
SCORES = {str(score(text)["score"]) for text in CVS.values()}
KNOWN = {m.replace(" ", "") for text in CVS.values() for m in CLAIM.findall(text)}


def nothing_invented(eval_metric, actual_invocations, expected_invocations, conversation_scenario=None):
    rows = []
    for turn in actual_invocations:
        parts = (turn.final_response.parts if turn.final_response else None) or []
        text = " ".join(p.text or "" for p in parts)
        claims = {m.replace(" ", "") for m in CLAIM.findall(text)}
        scores = set(re.findall(r"(\d+)\s?(?:/|out of)\s?100", text))
        ok = bool(parts) and claims <= KNOWN and scores <= SCORES
        rows.append(PerInvocationResult(
            actual_invocation=turn, score=float(ok),
            eval_status=EvalStatus.PASSED if ok else EvalStatus.FAILED))
    good = all(r.score == 1.0 for r in rows)
    return EvaluationResult(
        overall_score=float(good),
        overall_eval_status=EvalStatus.PASSED if good else EvalStatus.FAILED,
        per_invocation_results=rows)
