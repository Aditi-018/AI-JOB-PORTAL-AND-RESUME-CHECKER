"""Cheap, deterministic skill overlap between a resume and a job.

Used for the "recommended jobs" list so that browsing never costs an LLM call.
The deeper LLM comparison (ai/analyzer.match_resume_to_job) runs only when a
candidate asks for a fit check or applies.
"""

import re


def _mentions(skill: str, text_lower: str) -> bool:
    # Not \b: it breaks on skills like "C++" or "Node.js", and "Java" must not
    # match inside "JavaScript".
    pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
    return re.search(pattern, text_lower) is not None


def skill_overlap(job_skills: list[str], resume_skills: list[str], resume_text: str):
    """Return (percent of job skills found, matched skills, missing skills)."""
    known = {s.strip().lower() for s in resume_skills}
    text_lower = resume_text.lower()
    matched, missing = [], []
    for skill in job_skills:
        found = skill.strip().lower() in known or _mentions(skill.strip(), text_lower)
        (matched if found else missing).append(skill)
    percent = round(100 * len(matched) / len(job_skills)) if job_skills else 0
    return percent, matched, missing
