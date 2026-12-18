from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from .. import services
from ..ai import analyzer
from ..ai.resume_parser import UnreadableFileError, UnsupportedFileError, extract_text
from ..config import get_settings
from ..database import get_db
from ..deps import require_candidate
from ..models import Resume, User
from ..schemas import ResumeOut

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
def upload_resume(
    file: UploadFile = File(...),
    target_role: str | None = Form(default=None, max_length=160),
    user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
):
    max_bytes = get_settings().max_resume_mb * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"The file is larger than {get_settings().max_resume_mb} MB.",
        )

    filename = (file.filename or "resume")[:255]
    try:
        text = extract_text(filename, data)
    except UnsupportedFileError as exc:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, str(exc)) from exc
    except UnreadableFileError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc

    target_role = (target_role or "").strip() or None
    analysis = analyzer.analyze_resume(text, target_role)  # LLMError -> 503 (see main.py)

    resume = Resume(
        user_id=user.id, filename=filename, text=text, target_role=target_role, analysis=analysis
    )
    db.add(resume)
    db.commit()
    return resume


@router.get("/latest", response_model=ResumeOut | None)
def latest_resume(user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    """The candidate's most recent review, or null if they have not uploaded one yet."""
    return services.latest_resume(db, user.id)
