import os
import tempfile

# Must be set before the app is imported: the engine is created at import time.
_tmp = tempfile.mkdtemp(prefix="jobportal-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

from .fakes import ScriptedChatModel, StreamingScriptedChatModel  # noqa: E402


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


def register(client, role, email, name="Asha Rao", password="s3cretpass"):
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture
def candidate(client):
    return register(client, "candidate", "asha@example.com")


@pytest.fixture
def recruiter(client):
    return register(client, "recruiter", "ravi@example.com", name="Ravi Menon")


@pytest.fixture
def use_llm(monkeypatch):
    """Replace the real chat model with one that replays scripted responses."""

    def _use(*responses, streaming=False):
        model_class = StreamingScriptedChatModel if streaming else ScriptedChatModel
        model = model_class(responses=list(responses))
        monkeypatch.setattr("app.ai.llm.get_chat_model", lambda: model)
        return model

    return _use
