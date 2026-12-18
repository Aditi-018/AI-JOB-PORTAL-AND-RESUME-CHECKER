"""Test doubles for the LLM. No network, no API key."""

import json
import re

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import Field


class ScriptedChatModel(BaseChatModel):
    """Replays `responses` in order and records every prompt it was sent."""

    responses: list
    seen: list = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.seen.append(messages)
        nxt = self.responses.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return ChatResult(generations=[ChatGeneration(message=nxt)])

    def bind_tools(self, tools, **kwargs):
        return self

    def prompt_text(self, call: int = 0) -> str:
        return "\n".join(str(m.content) for m in self.seen[call])


class StreamingScriptedChatModel(ScriptedChatModel):
    """Same script, but delivered the way real providers stream: word by word,
    and tool calls split across chunks (the name only in the first one)."""

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        self.seen.append(messages)
        nxt = self.responses.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        for index, call in enumerate(nxt.tool_calls):
            args = json.dumps(call["args"])
            half = len(args) // 2
            first = {"name": call["name"], "args": args[:half], "id": call["id"], "index": index}
            rest = {"name": None, "args": args[half:], "id": None, "index": index}
            yield ChatGenerationChunk(message=AIMessageChunk(content="", tool_call_chunks=[first]))
            yield ChatGenerationChunk(message=AIMessageChunk(content="", tool_call_chunks=[rest]))
        for piece in re.split(r"(\s+)", nxt.content):
            if piece:
                yield ChatGenerationChunk(message=AIMessageChunk(content=piece))


def tool_call(name: str, args: dict) -> AIMessage:
    """An AI turn that calls a tool (also how structured output is returned)."""
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"call_{name}"}])


def say(text: str) -> AIMessage:
    return AIMessage(content=text)


# ---------- shared sample data ----------
RESUME_TEXT = """Asha Rao
Backend developer with 2 years of experience building Python services.
Skills: Python, FastAPI, PostgreSQL, Docker, JavaScript
Experience: Built REST APIs serving 50k requests a day at Acme Logistics.
Education: B.Tech Computer Science, 2024
"""

ANALYSIS_ARGS = {
    "candidate_name": "Asha Rao",
    "headline": "Backend developer with 2 years in Python APIs",
    "experience_years": 2,
    "skills": ["Python", "FastAPI", "PostgreSQL"],
    "impact": {"score": 6, "reason": "One quantified result."},
    "skills_relevance": {"score": 8, "reason": "Stack fits backend roles."},
    "clarity": {"score": 8, "reason": "Short and readable."},
    "ats_readiness": {"score": 5, "reason": "No projects section."},
    "strengths": ["Quantified API traffic"],
    "weaknesses": ["Only one measurable result"],
    "suggestions": [{"title": "Add a projects section", "detail": "Show two shipped projects.", "priority": "high"}],
    "missing_keywords": ["Kubernetes"],
    "suitable_roles": ["Backend Engineer"],
}

MATCH_ARGS = {
    "match_score": 82,
    "matched_skills": ["Python", "FastAPI"],
    "missing_skills": ["Kubernetes"],
    "summary": "Strong backend fit; no container orchestration experience.",
    "tips": ["Mention your Docker work"],
}


def analysis_call(**overrides) -> AIMessage:
    return tool_call("ResumeAnalysis", {**ANALYSIS_ARGS, **overrides})


def match_call(**overrides) -> AIMessage:
    return tool_call("JobMatch", {**MATCH_ARGS, **overrides})


def upload_resume(client, headers, content=RESUME_TEXT, filename="resume.txt", target_role=None):
    data = content if isinstance(content, bytes) else content.encode()
    form = {"target_role": target_role} if target_role else {}
    return client.post("/api/resumes", files={"file": (filename, data)}, data=form, headers=headers)


def make_pdf(text: str) -> bytes:
    """A minimal one-page, text-based PDF (no parentheses in `text`)."""
    content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)
