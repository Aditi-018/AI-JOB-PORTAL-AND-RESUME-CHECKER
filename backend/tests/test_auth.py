from .conftest import register

NEW_USER = {"name": "Asha Rao", "email": "Asha@Example.com", "password": "s3cretpass", "role": "candidate"}


def test_register_returns_token_and_user_without_password(client):
    res = client.post("/api/auth/register", json=NEW_USER)

    assert res.status_code == 201
    body = res.json()
    assert body["access_token"]
    assert body["user"]["email"] == "asha@example.com"
    assert body["user"]["role"] == "candidate"
    assert "password" not in str(body["user"]).lower()


def test_register_rejects_duplicate_email(client):
    client.post("/api/auth/register", json=NEW_USER)

    res = client.post("/api/auth/register", json={**NEW_USER, "email": "asha@example.com"})

    assert res.status_code == 409


def test_register_rejects_short_password(client):
    res = client.post("/api/auth/register", json={**NEW_USER, "password": "short"})

    assert res.status_code == 422


def test_register_rejects_unknown_role(client):
    res = client.post("/api/auth/register", json={**NEW_USER, "role": "admin"})

    assert res.status_code == 422


def test_login_token_authenticates_me(client):
    client.post("/api/auth/register", json=NEW_USER)

    login = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "s3cretpass"})
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})

    assert login.status_code == 200
    assert me.status_code == 200
    assert me.json()["name"] == "Asha Rao"


def test_login_with_wrong_password_is_rejected(client):
    client.post("/api/auth/register", json=NEW_USER)

    res = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "wrong-password"})

    assert res.status_code == 401


def test_me_requires_a_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_a_forged_token(client):
    res = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})

    assert res.status_code == 401


def test_register_helper_gives_working_headers(client):
    headers = register(client, "recruiter", "ravi@example.com", name="Ravi Menon")

    assert client.get("/api/auth/me", headers=headers).json()["role"] == "recruiter"


def test_health_reports_whether_the_ai_model_is_ready(client, use_llm, monkeypatch):
    use_llm()
    assert client.get("/api/health").json()["llm_ready"] is True

    def not_configured():
        from app.ai.llm import LLMError

        raise LLMError("no key")

    monkeypatch.setattr("app.ai.llm.get_chat_model", not_configured)
    health = client.get("/api/health").json()
    assert health["llm_ready"] is False
    assert health["llm_error"] == "no key"
