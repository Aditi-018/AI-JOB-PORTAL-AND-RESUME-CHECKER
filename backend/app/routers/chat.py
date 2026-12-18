import json
import logging

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..ai import chatbot, llm
from ..database import SessionLocal, get_db
from ..deps import get_optional_user
from ..models import ChatMessage, User
from ..schemas import ChatIn, ChatMessageOut

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

MAX_HISTORY_MESSAGES = 12  # what the model sees; older turns stay in the database

SessionId = Query(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


def _conversation(session_id: str, user_id: int | None):
    """A conversation belongs to (browser session, account); anonymous is its own scope."""
    owner = ChatMessage.user_id == user_id if user_id else ChatMessage.user_id.is_(None)
    return (ChatMessage.session_id == session_id, owner)


def _sse(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


@router.post("/stream")
def chat_stream(body: ChatIn, user: User | None = Depends(get_optional_user)):
    llm.get_chat_model()  # not configured -> plain 503 JSON before any streaming starts
    user_id = user.id if user else None

    def events():
        # Own session: the request-scoped one may be closed before streaming ends.
        with SessionLocal() as db:
            current = db.get(User, user_id) if user_id else None
            history = list(
                db.scalars(select(ChatMessage).where(*_conversation(body.session_id, user_id)).order_by(ChatMessage.id))
            )[-MAX_HISTORY_MESSAGES:]

            parts: list[str] = []
            try:
                for event in chatbot.stream_reply(db, current, history, body.message):
                    if event["type"] == "token":
                        parts.append(event["content"])
                    yield _sse(event)
                reply = "".join(parts).strip()
                if not reply:
                    raise ValueError("model returned an empty reply")
            except Exception as exc:
                logger.exception("Chat request failed")
                yield _sse({"type": "error", "message": llm.user_message(exc)})
            else:
                # Saved only on success, so history never ends on an unanswered question.
                db.add_all(
                    [
                        ChatMessage(session_id=body.session_id, user_id=user_id, role="user", content=body.message),
                        ChatMessage(session_id=body.session_id, user_id=user_id, role="assistant", content=reply),
                    ]
                )
                db.commit()
            yield _sse({"type": "done"})

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/history", response_model=list[ChatMessageOut])
def chat_history(
    session_id: str = SessionId,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    user_id = user.id if user else None
    return db.scalars(select(ChatMessage).where(*_conversation(session_id, user_id)).order_by(ChatMessage.id)).all()


@router.delete("/history", status_code=status.HTTP_204_NO_CONTENT)
def clear_history(
    session_id: str = SessionId,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    user_id = user.id if user else None
    db.execute(delete(ChatMessage).where(*_conversation(session_id, user_id)))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
