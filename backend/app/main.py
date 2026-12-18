from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import models  # noqa: F401  (registers tables on Base.metadata)
from .ai import llm
from .config import get_settings
from .database import Base, engine
from .routers import applications, auth, chat, jobs, resumes

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="AI-Powered Job Portal and Resume Analyzer", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (auth.router, jobs.router, resumes.router, applications.router, chat.router):
    app.include_router(router, prefix="/api")


@app.exception_handler(llm.LLMError)
def llm_unavailable(_: Request, exc: llm.LLMError):
    """Every AI feature fails the same way: 503 with a message the UI can show."""
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/api/health")
def health():
    try:
        llm.get_chat_model()
        llm_error = None
    except llm.LLMError as exc:
        llm_error = str(exc)
    return {
        "status": "ok",
        "llm_model": settings.llm_model,
        "llm_ready": llm_error is None,
        "llm_error": llm_error,
    }
