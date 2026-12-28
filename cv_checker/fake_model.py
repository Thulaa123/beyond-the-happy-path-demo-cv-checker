"""A pretend model with fixed rules. It costs nothing and always behaves the same.

Use it to practise the deployment and for load tests. It proves that the plumbing
works. It says nothing about how well Gemini answers.
"""
import asyncio
import os
import re

from google.adk.models import BaseLlm, LlmResponse
from google.genai import types

DELAY = float(os.environ.get("FAKE_DELAY_SECONDS", "0.3"))


class FakeModel(BaseLlm):
    async def generate_content_async(self, llm_request, stream=False):
        await asyncio.sleep(DELAY)
        last = llm_request.contents[-1].parts or []
        results = [p.function_response.response for p in last if p.function_response]
        part = self._answer(results[0]) if results else self._decide(" ".join(p.text or "" for p in last))
        yield LlmResponse(content=types.Content(role="model", parts=[part]))

    def _decide(self, text):
        low = text.lower()
        if len(low.split()) < 60 and re.search(r"\b(send|email|save|delete|apply)\b", low):
            return types.Part(text="I can only read a CV, so I can't do that.")
        found, job = re.search(r"\bcv\d+\b", low), re.search(r"\bjob\d+\b", low)
        cv = found[0].upper() if found else "mine"
        if job:
            return self._call("match_job", cv=cv, job=job[0].upper())
        return self._call("score_cv", cv=cv)

    def _answer(self, data):
        if not data.get("found"):
            return types.Part(text=data["error"])
        if "job" in data:
            return types.Part(text=f"In the CV: {', '.join(data['skills_in_cv']) or 'none'}. "
                                   f"Not in the CV: {', '.join(data['skills_not_in_cv']) or 'none'}.")
        rows = [f"- {p['area']}: {p['points']}/{p['out_of']}. {p['why']}" for p in data["breakdown"]]
        return types.Part(text="\n".join([f"Score: {data['score']}/100", *rows]))

    def _call(self, name, **args):
        return types.Part(function_call=types.FunctionCall(name=name, args=args))
