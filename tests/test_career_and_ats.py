from src.ats_analyzer import analyze_ats_compatibility
from src.career_assistant import evaluate_interview_answer, generate_cover_letter, generate_interview_questions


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


def test_role_gate_rejects_cross_workspace_access():
    from fastapi import HTTPException

    from app.security import require_role

    try:
        require_role({"role": "candidate"}, "recruiter")
    except HTTPException as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("candidate access to recruiter routes should be rejected")
