from .conftest import register

JOB = {
    "title": "Backend Engineer",
    "company": "Nimbus Labs",
    "location": "Bengaluru",
    "job_type": "full-time",
    "work_mode": "hybrid",
    "experience_min": 1,
    "salary": "12-18 LPA",
    "description": "Build and run Python APIs for our logistics platform. You own services end to end.",
    "skills": ["Python", "FastAPI", "PostgreSQL"],
}


def post_job(client, headers, **overrides):
    res = client.post("/api/jobs", json={**JOB, **overrides}, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def titles(res):
    return [job["title"] for job in res.json()]


def test_recruiter_posts_job_and_it_is_listed_publicly(client, recruiter):
    job = post_job(client, recruiter)

    listed = client.get("/api/jobs")

    assert titles(listed) == ["Backend Engineer"]
    assert client.get(f"/api/jobs/{job['id']}").json()["company"] == "Nimbus Labs"


def test_job_skills_are_trimmed_and_deduplicated(client, recruiter):
    job = post_job(client, recruiter, skills=[" Python", "python ", "", "FastAPI"])

    assert job["skills"] == ["Python", "FastAPI"]


def test_candidate_cannot_post_job(client, candidate):
    assert client.post("/api/jobs", json=JOB, headers=candidate).status_code == 403


def test_anonymous_cannot_post_job(client):
    assert client.post("/api/jobs", json=JOB).status_code == 401


def test_search_matches_title_company_and_skills(client, recruiter):
    post_job(client, recruiter)
    post_job(client, recruiter, title="Frontend Developer", skills=["React", "TypeScript"])

    assert titles(client.get("/api/jobs", params={"q": "react"})) == ["Frontend Developer"]
    assert titles(client.get("/api/jobs", params={"q": "backend"})) == ["Backend Engineer"]
    assert len(client.get("/api/jobs", params={"q": "nimbus"}).json()) == 2


def test_search_requires_every_word_to_match(client, recruiter):
    post_job(client, recruiter)
    post_job(client, recruiter, title="Frontend Developer", skills=["React"])

    assert titles(client.get("/api/jobs", params={"q": "nimbus react"})) == ["Frontend Developer"]


def test_filters_by_location_and_work_mode(client, recruiter):
    post_job(client, recruiter)
    post_job(client, recruiter, title="Data Analyst", location="Pune", work_mode="remote")

    assert titles(client.get("/api/jobs", params={"location": "pune"})) == ["Data Analyst"]
    assert titles(client.get("/api/jobs", params={"work_mode": "hybrid"})) == ["Backend Engineer"]


def test_location_filter_treats_bangalore_as_bengaluru(client, recruiter):
    post_job(client, recruiter)

    assert titles(client.get("/api/jobs", params={"location": "Bangalore"})) == ["Backend Engineer"]


def test_closed_jobs_are_hidden_from_the_public_list(client, recruiter):
    job = post_job(client, recruiter)

    res = client.put(f"/api/jobs/{job['id']}", json={**JOB, "is_open": False}, headers=recruiter)

    assert res.status_code == 200
    assert client.get("/api/jobs").json() == []


def test_only_the_owner_can_update_or_delete_a_job(client, recruiter):
    job = post_job(client, recruiter)
    other = register(client, "recruiter", "other@example.com", name="Other Recruiter")

    assert client.put(f"/api/jobs/{job['id']}", json=JOB, headers=other).status_code == 403
    assert client.delete(f"/api/jobs/{job['id']}", headers=other).status_code == 403
    assert client.delete(f"/api/jobs/{job['id']}", headers=recruiter).status_code == 204
    assert client.get(f"/api/jobs/{job['id']}").status_code == 404


def test_my_jobs_lists_only_my_jobs_with_applicant_count(client, recruiter):
    post_job(client, recruiter)
    other = register(client, "recruiter", "other@example.com", name="Other Recruiter")
    post_job(client, other, title="Someone else's job")

    mine = client.get("/api/jobs/mine", headers=recruiter).json()

    assert [(j["title"], j["applicant_count"]) for j in mine] == [("Backend Engineer", 0)]
