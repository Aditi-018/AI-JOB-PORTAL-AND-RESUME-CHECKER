"""Shapes the LLM must fill in (LangChain structured output).

Kept deliberately plain - no Optional fields, no numeric constraints - because
providers differ in which JSON-schema features they accept. Ranges are enforced
in code after the call instead (see analyzer.py).
"""

from typing import Literal

from pydantic import BaseModel, Field


class RubricScore(BaseModel):
    score: int = Field(description="Integer from 0 to 10.")
    reason: str = Field(description="One sentence justifying the score with evidence from the resume.")


class Suggestion(BaseModel):
    title: str = Field(description="Short imperative, e.g. 'Quantify your internship results'.")
    detail: str = Field(description="What exactly to change and why, in 1-2 sentences.")
    priority: Literal["high", "medium", "low"]


class ResumeAnalysis(BaseModel):
    """Structured review of one resume."""

    candidate_name: str = Field(description="Name on the resume, or an empty string if absent.")
    headline: str = Field(description="One-line professional summary of the candidate, at most 15 words.")
    experience_years: float = Field(
        description="Total professional experience in years (internships count). 0 if none or unclear."
    )
    skills: list[str] = Field(
        description="Skills explicitly present in the resume, deduplicated, at most 25. Do not infer."
    )
    impact: RubricScore = Field(description="Are achievements concrete and quantified?")
    skills_relevance: RubricScore = Field(
        description="Do skills and experience fit the target role (or one coherent role if none is given)?"
    )
    clarity: RubricScore = Field(description="Concise, well structured, free of filler and errors?")
    ats_readiness: RubricScore = Field(
        description="Standard sections, role keywords, and a layout a parser can read?"
    )
    strengths: list[str] = Field(description="2 to 4 specific strengths.")
    weaknesses: list[str] = Field(description="2 to 4 specific weaknesses.")
    suggestions: list[Suggestion] = Field(description="3 to 5 concrete edits, most important first.")
    missing_keywords: list[str] = Field(
        description="Keywords usually expected for the target role that the resume lacks, at most 10."
    )
    suitable_roles: list[str] = Field(description="Up to 4 job titles this resume fits today.")


class JobMatch(BaseModel):
    """How well one resume fits one job."""

    match_score: int = Field(description="Integer from 0 to 100.")
    matched_skills: list[str] = Field(description="Job requirements the resume clearly shows.")
    missing_skills: list[str] = Field(description="Job requirements the resume does not show.")
    summary: str = Field(description="Two sentences: the main reason for the score, then the main gap.")
    tips: list[str] = Field(description="Up to 3 honest ways to strengthen this application.")
