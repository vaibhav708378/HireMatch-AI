"""Unit tests for job analyzer, matching engine, ranker, skill gaps, and improver."""

from __future__ import annotations

from src.candidate_ranker import rank_candidates
from src.job_analyzer import analyze_job_description
from src.job_matcher import (
    calculate_match_score,
    calculate_skill_match,
    compute_detailed_match,
    find_missing_skills,
)
from src.resume_improver import (
    analyze_resume_improvements,
    generate_professional_summaries,
)
from src.resume_parser import parse_resume_text
from src.skill_gap_analyzer import build_skill_gap_report


def test_tfidf_empty_and_stopword_inputs():
    assert calculate_match_score("", "Python developer") == 0.0
    assert calculate_match_score("the and or with", "for from to") == 0.0


def test_alias_aware_missing_skills_and_coverage():
    missing = find_missing_skills(["ReactJS", "Postgres"], ["React", "PostgreSQL", "Docker"])
    assert missing == ["Docker"]
    cov = calculate_skill_match(["ReactJS", "Postgres"], ["React", "PostgreSQL", "Docker"])
    assert cov == 66.67


def test_job_analyzer_separates_required_and_preferred():
    jd = """
    We are hiring a Python Backend Developer.
    Responsibilities:
    - Build REST APIs using FastAPI and PostgreSQL.
    - Write automated Pytest test suites.
    Requirements:
    - Bachelor's degree in Computer Science.
    - 2-4 years of experience with Python, FastAPI, PostgreSQL, and Docker.
    Preferred:
    - Familiarity with AWS, Kubernetes, and Redis is a bonus.
    """
    job = analyze_job_description(jd, job_title="Python Backend Developer", company="Acme")
    assert "python" in job["required_skills"]
    assert "fastapi" in job["required_skills"]
    assert "aws" in job["preferred_skills"]
    assert job["experience_requirements"]["min_years"] == 2.0
    assert job["experience_requirements"]["max_years"] == 4.0
    assert "Bachelor" in job["education_requirements"]["required_degree"]
    assert len(job["responsibilities"]) >= 2


def test_detailed_match_score_and_formula_transparency():
    resume = parse_resume_text(
        "Aarav Patel\nEmail: a@example.com\n"
        "SKILLS\nPython, Flask, MySQL, Git\n"
        "EDUCATION\nBachelor of Technology in Computer Science\n"
        "EXPERIENCE\nFresher\n"
        "PROJECTS\nTask Tracker API using Flask and MySQL"
    )
    job = analyze_job_description(
        "Hiring Junior Python Developer (0-1 years). Bachelor's degree in CS. "
        "Required: Python, FastAPI, PostgreSQL, Docker, Git.",
        job_title="Junior Python Developer",
    )

    result = compute_detailed_match(resume, job, weights={"skills": 40, "semantic": 30, "experience": 20, "education": 10})
    assert 0 <= result["overall_match_score"] <= 100
    assert "Python" in result["matched_skills"]
    assert "FastAPI" in result["missing_skills"]
    # Flask is related to FastAPI; MySQL is related to PostgreSQL
    related_missing = {r["missing_skill"] for r in result["related_skills"]}
    assert "FastAPI" in related_missing
    assert "PostgreSQL" in related_missing
    assert "=" in result["calculation_formula"]
    assert "decision support" in result["disclaimer"].lower()


def test_candidate_ranker_ordering():
    candidates = [
        {"name": "Strong", "resume_text": "Python FastAPI MongoDB AWS Docker", "skills": ["python", "fastapi", "mongodb", "aws", "docker"]},
        {"name": "Weak", "resume_text": "Photoshop Illustrator Branding", "skills": ["photoshop"]},
    ]
    ranked = rank_candidates(candidates, "Python FastAPI MongoDB AWS Docker", ["python", "fastapi", "mongodb", "aws", "docker"])
    assert ranked[0]["name"] == "Strong"
    assert ranked[0]["rank"] == 1
    assert ranked[1]["rank"] == 2


def test_skill_gap_and_resume_improver_and_summaries():
    resume = parse_resume_text(
        "Riya Sen\n"
        "I worked on a Python web app. I was responsible for database scripts.\n"
        "SKILLS\nPython, SQL, Pandas\n"
        "PROJECTS\nChurn Model"
    )
    job = analyze_job_description(
        "Data Analyst role requiring Python, SQL, Pandas, Tableau, and Power BI.",
        job_title="Data Analyst",
    )
    gap = build_skill_gap_report(["Python", "SQL", "Pandas"], ["Tableau", "Power BI"], [], job_title="Data Analyst")
    assert gap["coverage_percentage"] == 60.0
    assert len(gap["recommendations"]) == 2
    assert "never add skills" in gap["integrity_note"].lower()

    imp = analyze_resume_improvements(resume, job)
    assert 0 <= imp["quality_score"] <= 100
    assert any("worked on" in s["title"].lower() or "responsible for" in s["title"].lower() for s in imp["suggestions"])
    assert "Education" in imp["missing_sections"]

    for mode in ("general", "job_specific", "short", "detailed"):
        out = generate_professional_summaries(resume, job, summary_type=mode)
        assert out["summary_type"] == mode
        assert out["generation_mode"] == "nlp_template"
        assert "Tableau" not in out["summary"]  # Must NOT invent missing skill!
