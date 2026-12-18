from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from .. import services
from ..ai import analyzer
from ..ai.llm import LLMError
from ..database import get_db
from ..deps import require_candidate, require_recruiter
from ..models import Application, Resume, User
from ..schemas import ApplicantOut, ApplicationOut, MatchOut, ResumeBrief, StatusIn, UserOut
from .jobs import get_job_or_404, get_owned_job

router = APIRouter(tags=["applications"])


def _resume_or_400(db: Session, user: User) -> Resume:
    resume = services.latest_resume(db, user.id)
    if resume is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Upload your resume first.")
    return resume


@router.post("/jobs/{job_id}/match", response_model=MatchOut)
def check_fit(job_id: int, user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    """LLM comparison of the candidate's latest resume with this job. Nothing is saved."""
    job = get_job_or_404(job_id, db)
    resume = _resume_or_400(db, user)
    return analyzer.match_resume_to_job(resume.text, job)


@router.post("/jobs/{job_id}/apply", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def apply_to_job(job_id: int, user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    job = get_job_or_404(job_id, db)
    if not job.is_open:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This job is no longer accepting applications.")
    resume = _resume_or_400(db, user)

    already = db.scalar(
        select(Application).where(Application.job_id == job.id, Application.candidate_id == user.id)
    )
    if already:
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already applied to this job.")

    # The AI score helps the recruiter sort applicants, but an application must
    # never be lost because the model was down.
    try:
        match = analyzer.match_resume_to_job(resume.text, job)
    except LLMError:
        match = None

    application = Application(
        job_id=job.id,
        candidate_id=user.id,
        resume_id=resume.id,
        match_score=match["match_score"] if match else None,
        match_summary=match["summary"] if match else None,
    )
    db.add(application)
    try:
        db.commit()
    except IntegrityError as exc:  # two simultaneous clicks
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already applied to this job.") from exc
    application.job = job
    return application


@router.get("/applications/mine", response_model=list[ApplicationOut])
def my_applications(user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    return services.applications_of(db, user.id)


@router.get("/jobs/{job_id}/applicants", response_model=list[ApplicantOut])
def job_applicants(job_id: int, user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    job = get_owned_job(job_id, user, db)
    applications = db.scalars(
        select(Application)
        .where(Application.job_id == job.id)
        .options(selectinload(Application.candidate), selectinload(Application.resume))
        .order_by(Application.match_score.desc().nulls_last(), Application.created_at)
    )
    out = []
    for a in applications:
        brief = None
        if a.resume:
            analysis = a.resume.analysis or {}
            brief = ResumeBrief(
                filename=a.resume.filename,
                headline=analysis.get("headline", ""),
                overall_score=analysis.get("overall_score"),
                experience_years=analysis.get("experience_years"),
                skills=analysis.get("skills", []),
            )
        out.append(
            ApplicantOut(
                id=a.id,
                status=a.status,
                match_score=a.match_score,
                match_summary=a.match_summary,
                created_at=a.created_at,
                candidate=UserOut.model_validate(a.candidate),
                resume=brief,
            )
        )
    return out


@router.patch("/applications/{application_id}", response_model=ApplicationOut)
def set_status(
    application_id: int,
    body: StatusIn,
    user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This application does not exist.")
    get_owned_job(application.job_id, user, db)  # 403 unless the recruiter owns the job
    application.status = body.status
    db.commit()
    return application
