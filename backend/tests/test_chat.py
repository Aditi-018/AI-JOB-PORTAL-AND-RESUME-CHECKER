import json

from app.ai.llm import LLMError

from .conftest import register
from .fakes import analysis_call, match_call, say, tool_call, upload_resume
from .test_jobs import post_job

SID = "session-abc12345"


def chat(client, message, headers=None, session_id=SID):
    return client.post(
        "/api/chat/stream", json={"message": message, "session_id": session_id}, headers=headers or {}
    )


def events(res):
    return [json.loads(block[len("data: "):]) for block in res.text.strip().split("\n\n")]


def reply_text(res):
    return "".join(e["content"] for e in events(res) if e["type"] == "token")


def history(client, headers=None, session_id=SID):
    res = client.get("/api/chat/history", params={"session_id": session_id}, headers=headers or {})
    return [(m["role"], m["content"]) for m in res.json()]


def test_chat_streams_the_models_answer_as_server_sent_events(client, use_llm):
    use_llm(say("Hello! How can I help?"))

    res = chat(client, "hi")

    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/event-stream")
    assert reply_text(res) == "Hello! How can I help?"
    assert events(res)[-1] == {"type": "done"}


def test_search_tool_feeds_real_jobs_from_the_database_to_the_model(client, recruiter, use_llm):
    job = post_job(client, recruiter)
    model = use_llm(tool_call("search_jobs", {"query": "python"}), say("Found one."))

    res = chat(client, "any python jobs?")

    assert {"type": "tool", "name": "search_jobs"} in events(res)
    tool_result = model.prompt_text(call=1)
    assert "Backend Engineer" in tool_result and "Nimbus Labs" in tool_result
    assert f"/jobs/{job['id']}" in tool_result
    assert reply_text(res) == "Found one."


def test_search_tool_falls_back_to_any_keyword_when_the_full_phrase_matches_nothing(
    client, recruiter, use_llm
):
    post_job(client, recruiter)
    model = use_llm(tool_call("search_jobs", {"query": "python developer jobs"}), say("ok"))

    chat(client, "python developer jobs")

    assert "Backend Engineer" in model.prompt_text(call=1)


def test_search_tool_ignores_a_job_type_the_model_made_up(client, recruiter, use_llm):
    post_job(client, recruiter)
    model = use_llm(tool_call("search_jobs", {"query": "python", "job_type": "Permanent"}), say("ok"))

    chat(client, "python jobs")

    assert "Backend Engineer" in model.prompt_text(call=1)


def test_search_tool_says_so_when_nothing_matches(client, use_llm):
    model = use_llm(tool_call("search_jobs", {"query": "cobol"}), say("Nothing right now."))

    chat(client, "cobol jobs?")

    assert "No open jobs match" in model.prompt_text(call=1)


def test_job_details_tool_returns_the_description(client, recruiter, use_llm):
    job = post_job(client, recruiter)
    model = use_llm(tool_call("get_job_details", {"job_id": job["id"]}), say("ok"))

    chat(client, "tell me about that job")

    assert "logistics platform" in model.prompt_text(call=1)


def test_conversation_is_saved_and_sent_back_to_the_model_next_turn(client, use_llm):
    use_llm(say("Hi! Ask me about jobs."))
    chat(client, "hello there")
    model = use_llm(say("Sure."))

    chat(client, "and remote ones?")

    assert "hello there" in model.prompt_text() and "Hi! Ask me about jobs." in model.prompt_text()
    assert history(client) == [
        ("user", "hello there"),
        ("assistant", "Hi! Ask me about jobs."),
        ("user", "and remote ones?"),
        ("assistant", "Sure."),
    ]


def test_history_is_private_to_the_logged_in_user(client, candidate, use_llm):
    use_llm(say("Noted."))
    chat(client, "my salary expectation is private", headers=candidate)
    other = register(client, "candidate", "other@example.com", name="Other Person")

    assert history(client) == []
    assert history(client, headers=other) == []
    assert len(history(client, headers=candidate)) == 2


def test_model_is_told_who_it_is_talking_to(client, candidate, use_llm):
    model = use_llm(say("Hi Asha."))

    chat(client, "hi", headers=candidate)

    assert "Asha Rao" in model.prompt_text() and "candidate" in model.prompt_text()


def test_resume_tool_tells_anonymous_visitors_to_log_in(client, use_llm):
    model = use_llm(tool_call("get_my_resume_review", {}), say("Please log in."))

    chat(client, "how is my resume?")

    assert "not logged in" in model.prompt_text(call=1)


def test_resume_tool_returns_the_candidates_own_analysis(client, candidate, use_llm):
    use_llm(analysis_call())
    upload_resume(client, candidate)
    model = use_llm(tool_call("get_my_resume_review", {}), say("Here is the summary."))

    chat(client, "how is my resume?", headers=candidate)

    review = model.prompt_text(call=1)
    assert "Add a projects section" in review and "67" in review


def test_applications_tool_lists_the_candidates_applications(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), match_call())
    job = post_job(client, recruiter)
    upload_resume(client, candidate)
    client.post(f"/api/jobs/{job['id']}/apply", headers=candidate)
    model = use_llm(tool_call("get_my_applications", {}), say("You applied to one job."))

    chat(client, "status of my applications?", headers=candidate)

    assert "Backend Engineer" in model.prompt_text(call=1) and "applied" in model.prompt_text(call=1)


def test_recommend_tool_uses_skill_overlap(client, candidate, recruiter, use_llm):
    use_llm(analysis_call())
    upload_resume(client, candidate)
    post_job(client, recruiter, title="Platform Engineer", skills=["Python", "Kubernetes"])
    model = use_llm(tool_call("recommend_jobs_for_me", {}), say("Try this one."))

    chat(client, "what should I apply to?", headers=candidate)

    assert "Platform Engineer" in model.prompt_text(call=1) and "Kubernetes" in model.prompt_text(call=1)


def test_chat_returns_503_before_streaming_when_no_model_is_configured(client, monkeypatch):
    def not_configured():
        raise LLMError("AI model is not available. Check LLM_MODEL and the API key.")

    monkeypatch.setattr("app.ai.llm.get_chat_model", not_configured)

    res = chat(client, "hi")

    assert res.status_code == 503
    assert "API key" in res.json()["detail"]


def test_model_failure_mid_stream_sends_an_error_event_and_saves_nothing(client, use_llm):
    use_llm(RuntimeError("provider exploded: secret-internal-detail"))

    res = chat(client, "hi")

    assert [e["type"] for e in events(res)] == ["error", "done"]
    assert "secret-internal-detail" not in res.text
    assert history(client) == []


def test_clearing_history_removes_the_conversation(client, use_llm):
    use_llm(say("Hello."))
    chat(client, "hi")

    res = client.delete("/api/chat/history", params={"session_id": SID})

    assert res.status_code == 204
    assert history(client) == []


def test_empty_message_is_rejected(client):
    assert chat(client, "").status_code == 422


def test_streaming_model_tokens_arrive_one_by_one_and_tool_is_announced_once(client, recruiter, use_llm):
    post_job(client, recruiter)
    use_llm(
        say("Let me look."),
        streaming=True,
    )
    first = chat(client, "hi")
    use_llm(tool_call("search_jobs", {"query": "python"}), say("Found one job."), streaming=True)

    second = chat(client, "python jobs?")

    assert [e["content"] for e in events(first) if e["type"] == "token"] == ["Let", " ", "me", " ", "look."]
    assert [e for e in events(second) if e["type"] == "tool"] == [{"type": "tool", "name": "search_jobs"}]
    assert reply_text(second) == "Found one job."


def test_search_tool_accepts_null_for_filters_the_model_did_not_use(client, recruiter, use_llm):
    post_job(client, recruiter)
    args = {"query": "python", "location": None, "job_type": None, "work_mode": None}
    model = use_llm(tool_call("search_jobs", args), say("ok"))

    chat(client, "python jobs")

    assert "Backend Engineer" in model.prompt_text(call=1)


def test_rate_limit_during_chat_tells_the_user_to_wait(client, use_llm):
    use_llm(RuntimeError("Error code: 429 - Rate limit reached for model"))

    res = chat(client, "hi")

    assert "rate limit" in events(res)[0]["message"].lower()


def test_search_tool_schema_lets_the_provider_accept_null_filters():
    # Groq validates tool arguments against this schema on its side, and
    # Llama models often send null for filters they do not need.
    from app.ai.chatbot import build_tools

    schema = build_tools(db=None, user=None)[0].args_schema.model_json_schema()

    for name in ("query", "location", "job_type", "work_mode"):
        assert {"type": "null"} in schema["properties"][name].get("anyOf", []), name
