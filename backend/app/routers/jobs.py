from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import services
from ..database import get_db
from ..deps import require_candidate, require_recruiter
from ..models import Application, Job, User
from ..schemas import JobIn, JobOut, MyJobOut, RecommendedJobOut

router = APIRouter(prefix="/jobs", tags=["jobs"])


def get_job_or_404(job_id: int, db: Session) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This job does not exist.")
    return job


def get_owned_job(job_id: int, user: User, db: Session) -> Job:
    job = get_job_or_404(job_id, db)
    if job.recruiter_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only manage jobs you posted.")
    return job


@router.get("", response_model=list[JobOut])
def list_jobs(
    q: str = "",
    location: str = "",
    job_type: str = "",
    work_mode: str = "",
    db: Session = Depends(get_db),
):
    return services.search_jobs(db, q=q, location=location, job_type=job_type, work_mode=work_mode)


# NOTE: fixed paths such as /mine must be declared before /{job_id}.
@router.get("/mine", response_model=list[MyJobOut])
def my_jobs(user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Job, func.count(Application.id))
        .outerjoin(Application, Application.job_id == Job.id)
        .where(Job.recruiter_id == user.id)
        .group_by(Job.id)
        .order_by(Job.created_at.desc(), Job.id.desc())
    ).all()
    return [
        MyJobOut(**JobOut.model_validate(job).model_dump(), applicant_count=count) for job, count in rows
    ]


@router.get("/recommended", response_model=list[RecommendedJobOut])
def recommended_jobs(
    limit: int = Query(default=50, ge=1, le=100),
    user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
):
    return services.recommend_jobs(db, services.latest_resume(db, user.id), limit=limit)


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(body: JobIn, user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    job = Job(recruiter_id=user.id, **body.model_dump())
    db.add(job)
    db.commit()
    return job


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    return get_job_or_404(job_id, db)


@router.put("/{job_id}", response_model=JobOut)
def update_job(
    job_id: int, body: JobIn, user: User = Depends(require_recruiter), db: Session = Depends(get_db)
):
    job = get_owned_job(job_id, user, db)
    for field, value in body.model_dump().items():
        setattr(job, field, value)
    db.commit()
    return job


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: int, user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    db.delete(get_owned_job(job_id, user, db))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
