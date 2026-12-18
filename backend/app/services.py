"""Database queries shared by the REST API and the chatbot's tools."""

from sqlalchemy import String, cast, or_, select
from sqlalchemy.orm import Session, selectinload

from .matching import skill_overlap
from .models import Application, Job, Resume

# Cities people type under more than one name.
_LOCATION_ALIASES = [
    {"bengaluru", "bangalore"},
    {"gurugram", "gurgaon"},
    {"mumbai", "bombay"},
    {"chennai", "madras"},
    {"kolkata", "calcutta"},
]


def _location_terms(location: str) -> set[str]:
    loc = location.strip().lower()
    for group in _LOCATION_ALIASES:
        if loc in group:
            return group
    return {loc}


def _term_filter(term: str):
    like = f"%{term}%"
    return or_(
        Job.title.ilike(like),
        Job.company.ilike(like),
        Job.description.ilike(like),
        cast(Job.skills, String).ilike(like),
    )


def search_jobs(
    db: Session,
    q: str = "",
    location: str = "",
    job_type: str = "",
    work_mode: str = "",
    match_any: bool = False,
    limit: int = 50,
) -> list[Job]:
    """Open jobs, newest first. Every word of `q` must match unless `match_any`."""
    stmt = select(Job).where(Job.is_open.is_(True))

    terms = [_term_filter(t) for t in q.split()]
    if terms:
        stmt = stmt.where(or_(*terms)) if match_any else stmt.where(*terms)
    if location.strip():
        stmt = stmt.where(or_(*(Job.location.ilike(f"%{t}%") for t in _location_terms(location))))
    if job_type:
        stmt = stmt.where(Job.job_type == job_type)
    if work_mode:
        stmt = stmt.where(Job.work_mode == work_mode)

    stmt = stmt.order_by(Job.created_at.desc(), Job.id.desc()).limit(limit)
    return list(db.scalars(stmt))


def latest_resume(db: Session, user_id: int) -> Resume | None:
    return db.scalar(
        select(Resume).where(Resume.user_id == user_id).order_by(Resume.created_at.desc(), Resume.id.desc())
    )


def applications_of(db: Session, candidate_id: int) -> list[Application]:
    stmt = (
        select(Application)
        .where(Application.candidate_id == candidate_id)
        .options(selectinload(Application.job))
        .order_by(Application.created_at.desc(), Application.id.desc())
    )
    return list(db.scalars(stmt))


def recommend_jobs(db: Session, resume: Resume | None, limit: int = 10) -> list[dict]:
    """Open jobs ranked by how many of their listed skills the resume shows."""
    if resume is None:
        return []
    resume_skills = (resume.analysis or {}).get("skills", [])
    ranked = []
    for job in search_jobs(db, limit=500):
        overlap, matched, missing = skill_overlap(job.skills, resume_skills, resume.text)
        if overlap > 0:
            ranked.append({"job": job, "overlap": overlap, "matched_skills": matched, "missing_skills": missing})
    ranked.sort(key=lambda r: r["overlap"], reverse=True)
    return ranked[:limit]
