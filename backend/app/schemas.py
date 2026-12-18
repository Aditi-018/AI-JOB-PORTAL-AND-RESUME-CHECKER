from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PlainSerializer, field_validator


def _as_utc_iso(value: datetime) -> str:
    # SQLite hands back naive datetimes; everything we store is UTC.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


UTCDatetime = Annotated[datetime, PlainSerializer(_as_utc_iso, return_type=str)]

Role = Literal["candidate", "recruiter"]
JobType = Literal["full-time", "internship", "contract", "part-time"]
WorkMode = Literal["onsite", "hybrid", "remote"]
ApplicationStatus = Literal["applied", "shortlisted", "rejected"]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth ----------
class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Role

    @field_validator("email")
    @classmethod
    def _lowercase_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("password")
    @classmethod
    def _fits_bcrypt(cls, v: str) -> str:
        if len(v.encode()) > 72:
            raise ValueError("Password must be at most 72 bytes.")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def _lowercase_email(cls, v: str) -> str:
        return v.lower()


class UserOut(ORMModel):
    id: int
    name: str
    email: str
    role: Role


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- jobs ----------
class JobIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    company: str = Field(min_length=1, max_length=160)
    location: str = Field(min_length=1, max_length=120)
    job_type: JobType
    work_mode: WorkMode
    experience_min: int = Field(default=0, ge=0, le=40)
    salary: str | None = Field(default=None, max_length=80)
    description: str = Field(min_length=30, max_length=8000)
    skills: list[str] = Field(default_factory=list, max_length=30)
    is_open: bool = True

    @field_validator("skills")
    @classmethod
    def _clean_skills(cls, skills: list[str]) -> list[str]:
        seen, cleaned = set(), []
        for skill in skills:
            skill = skill.strip()
            if skill and skill.lower() not in seen:
                seen.add(skill.lower())
                cleaned.append(skill[:40])
        return cleaned


class JobOut(ORMModel):
    id: int
    recruiter_id: int
    title: str
    company: str
    location: str
    job_type: str
    work_mode: str
    experience_min: int
    salary: str | None
    description: str
    skills: list[str]
    is_open: bool
    created_at: UTCDatetime


class MyJobOut(JobOut):
    applicant_count: int


class RecommendedJobOut(BaseModel):
    job: JobOut
    overlap: int  # % of the job's listed skills found in the resume
    matched_skills: list[str]
    missing_skills: list[str]


# ---------- resumes & matching ----------
class ResumeOut(ORMModel):
    id: int
    filename: str
    target_role: str | None
    analysis: dict
    created_at: UTCDatetime


class MatchOut(BaseModel):
    match_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    summary: str
    tips: list[str]


# ---------- applications ----------
class ApplicationOut(ORMModel):
    id: int
    status: str
    match_score: int | None
    match_summary: str | None
    created_at: UTCDatetime
    job: JobOut


class ResumeBrief(BaseModel):
    filename: str
    headline: str
    overall_score: int | None
    experience_years: float | None
    skills: list[str]


class ApplicantOut(BaseModel):
    id: int
    status: str
    match_score: int | None
    match_summary: str | None
    created_at: UTCDatetime
    candidate: UserOut
    resume: ResumeBrief | None


class StatusIn(BaseModel):
    status: ApplicationStatus


# ---------- chat ----------
class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class ChatMessageOut(ORMModel):
    role: str
    content: str
    created_at: UTCDatetime
