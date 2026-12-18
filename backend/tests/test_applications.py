from .conftest import register
from .fakes import analysis_call, match_call, upload_resume
from .test_jobs import JOB, post_job


def apply(client, headers, job_id):
    return client.post(f"/api/jobs/{job_id}/apply", headers=headers)


def test_apply_requires_a_resume(client, candidate, recruiter):
    job = post_job(client, recruiter)

    res = apply(client, candidate, job["id"])

    assert res.status_code == 400
    assert "resume" in res.json()["detail"].lower()


def test_apply_stores_the_ai_match_score(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), match_call())
    job = post_job(client, recruiter)
    upload_resume(client, candidate)

    res = apply(client, candidate, job["id"])

    assert res.status_code == 201
    assert res.json()["match_score"] == 82
    mine = client.get("/api/applications/mine", headers=candidate).json()
    assert [(a["job"]["title"], a["status"]) for a in mine] == [("Backend Engineer", "applied")]


def test_applying_twice_is_rejected(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), match_call())
    job = post_job(client, recruiter)
    upload_resume(client, candidate)
    apply(client, candidate, job["id"])

    assert apply(client, candidate, job["id"]).status_code == 409


def test_apply_still_succeeds_when_the_ai_match_fails(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), RuntimeError("model down"))
    job = post_job(client, recruiter)
    upload_resume(client, candidate)

    res = apply(client, candidate, job["id"])

    assert res.status_code == 201
    assert res.json()["match_score"] is None


def test_cannot_apply_to_a_closed_job(client, candidate, recruiter, use_llm):
    use_llm(analysis_call())
    job = post_job(client, recruiter, is_open=False)
    upload_resume(client, candidate)

    assert apply(client, candidate, job["id"]).status_code == 400


def test_recruiter_sees_applicants_with_score_and_resume_summary(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), match_call())
    job = post_job(client, recruiter)
    upload_resume(client, candidate)
    apply(client, candidate, job["id"])

    applicants = client.get(f"/api/jobs/{job['id']}/applicants", headers=recruiter).json()

    assert len(applicants) == 1
    assert applicants[0]["candidate"]["name"] == "Asha Rao"
    assert applicants[0]["match_score"] == 82
    assert applicants[0]["resume"]["overall_score"] == 67
    assert applicants[0]["resume"]["headline"].startswith("Backend developer")
    assert client.get("/api/jobs/mine", headers=recruiter).json()[0]["applicant_count"] == 1


def test_other_recruiters_cannot_see_or_change_applications(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), match_call())
    job = post_job(client, recruiter)
    upload_resume(client, candidate)
    application = apply(client, candidate, job["id"]).json()
    other = register(client, "recruiter", "other@example.com", name="Other Recruiter")

    assert client.get(f"/api/jobs/{job['id']}/applicants", headers=other).status_code == 403
    res = client.patch(f"/api/applications/{application['id']}", json={"status": "rejected"}, headers=other)
    assert res.status_code == 403


def test_recruiter_shortlists_and_the_candidate_sees_it(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), match_call())
    job = post_job(client, recruiter)
    upload_resume(client, candidate)
    application = apply(client, candidate, job["id"]).json()

    res = client.patch(
        f"/api/applications/{application['id']}", json={"status": "shortlisted"}, headers=recruiter
    )

    assert res.status_code == 200
    assert client.get("/api/applications/mine", headers=candidate).json()[0]["status"] == "shortlisted"


def test_deleting_a_job_removes_its_applications(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), match_call())
    job = post_job(client, recruiter)
    upload_resume(client, candidate)
    apply(client, candidate, job["id"])

    client.delete(f"/api/jobs/{job['id']}", headers=recruiter)

    assert client.get("/api/applications/mine", headers=candidate).json() == []


# ---------- on-demand fit check ----------
def test_fit_check_returns_a_match_without_applying(client, candidate, recruiter, use_llm):
    model = use_llm(analysis_call(), match_call())
    job = post_job(client, recruiter)
    upload_resume(client, candidate)

    res = client.post(f"/api/jobs/{job['id']}/match", headers=candidate)

    assert res.status_code == 200
    assert res.json()["missing_skills"] == ["Kubernetes"]
    assert JOB["description"] in model.prompt_text(call=1)
    assert client.get("/api/applications/mine", headers=candidate).json() == []


def test_fit_check_clamps_the_score_to_100(client, candidate, recruiter, use_llm):
    use_llm(analysis_call(), match_call(match_score=140))
    job = post_job(client, recruiter)
    upload_resume(client, candidate)

    assert client.post(f"/api/jobs/{job['id']}/match", headers=candidate).json()["match_score"] == 100


def test_fit_check_requires_a_resume(client, candidate, recruiter):
    job = post_job(client, recruiter)

    assert client.post(f"/api/jobs/{job['id']}/match", headers=candidate).status_code == 400
