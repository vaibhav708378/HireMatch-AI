from io import BytesIO

from pypdf import PdfReader

from src.ats_analyzer import analyze_ats_compatibility
from src.career_assistant import evaluate_interview_answer, generate_cover_letter, generate_interview_questions
from src.report_generator import generate_match_report_pdf
from src.skill_gap_analyzer import build_career_roadmap, build_skill_gap_report


def test_cover_letter_uses_only_resume_facts_when_llm_is_not_configured():
    resume = {
        "candidate_name": "Asha Rao",
        "summary": "Python developer focused on backend services",
        "technical_skills": ["Python", "FastAPI"],
        "work_experience": [{"raw": "Built internal APIs using FastAPI"}],
    }
    result = generate_cover_letter(resume, "Backend Engineer", "Example Co", "Build Python APIs and maintain backend services.")
    assert result["generation_mode"] == "factual_template"
    assert "Asha Rao" in result["letter"]
    assert "Python" in result["letter"]
    assert "increased revenue" not in result["letter"].lower()


def test_interview_questions_use_role_and_resume_project_context():
    questions = generate_interview_questions(
        "Data Engineer", "advanced", "mixed",
        resume={"projects": [{"name": "Streaming Pipeline"}]},
        job_description="Required: Python, Apache Spark, PostgreSQL. Build data pipelines.",
    )
    assert questions
    assert any("Data Engineer" in question["question"] for question in questions)
    assert any("Streaming Pipeline" in question["question"] for question in questions)
    assert any("Python" in question["question"] or "Spark" in question["question"] for question in questions)


def test_interview_feedback_returns_explainable_practice_signals():
    question = {"answer_guidance": "Define the problem, explain your approach, discuss trade-offs, and validate the result."}
    result = evaluate_interview_answer(
        "I would define the problem, explain my approach, discuss trade-offs, and validate the result with tests. "
        "Then I would share the outcome and any remaining risks with the team.",
        question,
    )
    assert 0 <= result["score"] <= 100
    assert result["covered_topics"]
    assert result["method"].startswith("topic coverage")


def test_ats_estimate_exposes_breakdown_and_document_findings():
    report = analyze_ats_compatibility({
        "primary_email": "asha@example.com",
        "skills": ["python"],
        "sections_detected": ["skills", "experience"],
        "work_experience": [{"raw": "Python backend engineering"}],
        "word_count": 420,
        "resume_text": "Python backend engineer with experience building services. " * 50,
        "extraction_warnings": [],
    })
    assert 0 <= report["ats_score"] <= 100
    assert report["score_breakdown"]["job_keyword_coverage"] is None
    assert report["checks"]["contact_information"] is True
    assert "specific ATS vendor" in report["method"]


def test_career_roadmap_has_learning_evidence_and_resume_integrity_stages():
    gap_report = build_skill_gap_report(
        matched_skills=["Python"], missing_skills=["Docker"], related_skills=[], job_title="Backend Engineer"
    )
    roadmap = build_career_roadmap(gap_report)
    assert [phase["number"] for phase in roadmap["phases"]] == [1, 2, 3]
    assert "Docker" in roadmap["focus_skills"]
    assert "Only add Docker" in roadmap["phases"][2]["activities"][0]


def test_match_pdf_report_is_a_readable_paginated_pdf():
    pdf_bytes = generate_match_report_pdf("# HireMatch-AI Report\n\nOverall Match Score: 82%\n")
    reader = PdfReader(BytesIO(pdf_bytes))
    assert len(reader.pages) == 1
    assert "Overall Match Score: 82%" in reader.pages[0].extract_text()


def test_role_gate_rejects_cross_workspace_access():
    from fastapi import HTTPException

    from app.security import require_role

    try:
        require_role({"role": "candidate"}, "recruiter")
    except HTTPException as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("candidate access to recruiter routes should be rejected")


def test_recruiter_marketplace_application_and_candidate_ranking_flow(client):
    recruiter = client.post("/auth/register", json={
        "full_name": "Recruiter User", "email": "recruiter-flow@example.com",
        "password": "Password123", "role": "recruiter",
    })
    assert recruiter.status_code == 201, recruiter.text
    recruiter_headers = {"Authorization": f"Bearer {recruiter.json()['access_token']}"}
    assert recruiter.json()["user"]["role"] == "recruiter"

    posted = client.post("/recruiter/jobs", headers=recruiter_headers, json={
        "job_title": "Python Backend Engineer", "company": "Northwind Labs",
        "location": "Pune", "employment_type": "Full-time", "is_remote": False,
        "salary_range": "", "experience_required": "2 years",
        "job_description": "Required: Python and FastAPI. Build secure backend APIs, write tests, and support MongoDB services.",
        "status": "published",
    })
    assert posted.status_code == 201, posted.text
    job_id = posted.json()["job"]["id"]

    candidate = client.post("/auth/register", json={
        "full_name": "Asha Candidate", "email": "candidate-flow@example.com",
        "password": "Password123", "role": "candidate",
    })
    assert candidate.status_code == 201, candidate.text
    candidate_headers = {"Authorization": f"Bearer {candidate.json()['access_token']}"}
    resume_text = (
        "Asha Candidate\nasha@example.com\n+91 9876543210\n\n"
        "SUMMARY\nBackend developer building reliable API services.\n\n"
        "SKILLS\nPython, FastAPI, MongoDB, SQL, pytest\n\n"
        "EXPERIENCE\nBackend Engineer | 2022 - 2024\nBuilt REST APIs and automated tests.\n\n"
        "EDUCATION\nBachelor of Engineering in Computer Science\n"
    )
    uploaded = client.post("/resumes/upload", headers=candidate_headers, files={"file": ("asha-resume.txt", resume_text.encode(), "text/plain")})
    assert uploaded.status_code == 201, uploaded.text
    resume_id = uploaded.json()["resume"]["id"]

    listing = client.get(f"/marketplace/jobs?resume_id={resume_id}", headers=candidate_headers)
    assert listing.status_code == 200, listing.text
    assert listing.json()["items"][0]["id"] == job_id
    assert 0 <= listing.json()["items"][0]["match"]["score"] <= 100

    ats = client.post("/resumes/ats-score", headers=candidate_headers, json={"resume_id": resume_id, "job_description": "Required: Python and FastAPI. Build secure backend APIs."})
    assert ats.status_code == 200, ats.text
    assert 0 <= ats.json()["analysis"]["ats_score"] <= 100

    comparisons = client.post("/matching/compare", headers=candidate_headers, json={
        "resume_id": resume_id,
        "jobs": [
            {
                "job_title": "Backend Engineer", "company": "Northwind Labs",
                "experience_required": "2 years",
                "job_description": "Required: Python, FastAPI, and MongoDB. Build secure backend APIs and automated tests.",
            },
            {
                "job_title": "Frontend Engineer", "company": "Contoso",
                "experience_required": "2 years",
                "job_description": "Required: React, TypeScript, CSS, and browser accessibility. Build responsive web interfaces.",
            },
        ],
    })
    assert comparisons.status_code == 200, comparisons.text
    assert comparisons.json()["total"] == 2
    assert [item["rank"] for item in comparisons.json()["comparisons"]] == [1, 2]
    assert all(0 <= item["overall_match_score"] <= 100 for item in comparisons.json()["comparisons"])

    letter = client.post("/career/cover-letter", headers=candidate_headers, json={"resume_id": resume_id, "job_id": job_id})
    assert letter.status_code == 200, letter.text
    assert "Python Backend Engineer" in letter.json()["letter"]

    interview = client.post("/career/interviews", headers=candidate_headers, json={"role": "Python Backend Engineer", "difficulty": "intermediate", "interview_type": "mixed", "resume_id": resume_id, "job_description": "Required: Python and FastAPI."})
    assert interview.status_code == 200, interview.text
    session = interview.json()["session"]
    answer = client.post(f"/career/interviews/{session['id']}/answer", headers=candidate_headers, json={"question_id": session["questions"][0]["id"], "answer": "I would define the problem, explain the approach, test edge cases, and discuss trade-offs with the team."})
    assert answer.status_code == 200, answer.text
    assert 0 <= answer.json()["feedback"]["score"] <= 100
    interview_analytics = client.get("/career/interviews/analytics", headers=candidate_headers)
    assert interview_analytics.status_code == 200, interview_analytics.text
    assert interview_analytics.json()["answers_reviewed"] == 1

    applied = client.post(f"/marketplace/jobs/{job_id}/apply", headers=candidate_headers, json={"resume_id": resume_id})
    assert applied.status_code == 201, applied.text
    duplicate = client.post(f"/marketplace/jobs/{job_id}/apply", headers=candidate_headers, json={"resume_id": resume_id})
    assert duplicate.status_code == 409

    ranked = client.get(f"/recruiter/jobs/{job_id}/candidates", headers=recruiter_headers)
    assert ranked.status_code == 200, ranked.text
    assert ranked.json()["total"] == 1
    assert ranked.json()["candidates"][0]["candidate_email"] == "candidate-flow@example.com"
    application_id = applied.json()["application"]["id"]
    source_resume = client.get(
        f"/recruiter/jobs/{job_id}/candidates/{application_id}/resume",
        headers=recruiter_headers,
    )
    assert source_resume.status_code == 200
    assert source_resume.headers["cache-control"] == "private, no-store"
    assert source_resume.headers["content-type"].startswith("text/plain")
    assert b"Backend developer building reliable API services." in source_resume.content
    assert client.get(
        f"/recruiter/jobs/{job_id}/candidates/{application_id}/resume",
        headers=candidate_headers,
    ).status_code == 403

    bulk = client.post(f"/recruiter/jobs/{job_id}/screen", headers=recruiter_headers, files=[
        ("files", ("bulk-resume.txt", resume_text.encode(), "text/plain")),
    ])
    assert bulk.status_code == 201, bulk.text
    assert bulk.json()["screened"][0]["filename"] == "bulk-resume.txt"
    assert client.get(f"/recruiter/jobs/{job_id}/screenings", headers=recruiter_headers).json()["total"] == 1

    status_update = client.patch(f"/recruiter/applications/{applied.json()['application']['id']}/status?status=Interview", headers=recruiter_headers)
    assert status_update.status_code == 200, status_update.text
    assert client.get("/recruiter/dashboard", headers=candidate_headers).status_code == 403
    assert client.get("/marketplace/jobs", headers=recruiter_headers).status_code == 403
    assert client.get("/resumes", headers=recruiter_headers).status_code == 403
