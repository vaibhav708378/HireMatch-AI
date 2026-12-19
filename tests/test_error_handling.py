"""Tests for error handling, path traversal safety, and missing external services."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import HTTPException

from app.config import ScoringWeights
from app.security import sanitize_filename, validate_safe_upload_path
from src.resume_improver import generate_professional_summaries
from src.resume_parser import parse_resume_text


def test_path_traversal_sanitization(tmp_path: Path):
    safe_name = sanitize_filename("../../etc/passwd.txt")
    assert ".." not in safe_name
    assert "/" not in safe_name
    assert "\\" not in safe_name

    resolved = validate_safe_upload_path(tmp_path, "../../outside.pdf")
    assert tmp_path.resolve() in resolved.parents


def test_scoring_weights_zero_sum_falls_back_safely():
    w = ScoringWeights(skills=0, semantic=0, experience=0, education=0)
    norm = w.normalized()
    assert round(sum(norm.values()), 2) == 1.0


def test_llm_unavailable_gracefully_falls_back(monkeypatch):
    def fake_post(*args, **kwargs):
        raise RuntimeError("External LLM down")

    monkeypatch.setattr("src.resume_improver.httpx.post", fake_post)
    resume = parse_resume_text("Dev User\nPython FastAPI MongoDB\nPROJECTS\nResume Analyzer")
    out = generate_professional_summaries(
        resume,
        job_data=None,
        summary_type="general",
        llm_provider="openai",
        llm_api_key="dummy-key-not-real",
    )
    assert out["llm_used"] is False
    assert out["generation_mode"] == "nlp_template"
    assert "Python" in out["summary"]


def test_unauthenticated_access_rejected(client):
    assert client.get("/resumes").status_code == 401
    assert client.get("/jobs").status_code == 401
    assert client.get("/applications").status_code == 401
    assert client.get("/dashboard/stats").status_code == 401
    assert client.get("/profile").status_code == 401


def test_invalid_object_id_returns_400(client):
    reg = client.post(
        "/auth/register",
        json={"full_name": "ID Tester", "email": "idtest@example.com", "password": "Password123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert client.get("/resumes/not-an-id", headers=headers).status_code == 400
    assert client.get("/jobs/not-an-id", headers=headers).status_code == 400
    assert client.get("/matching/not-an-id", headers=headers).status_code == 400
    assert client.get("/applications/not-an-id", headers=headers).status_code == 400


def test_empty_file_validation_raises():
    from app.security import validate_file_magic

    with pytest.raises(HTTPException):
        validate_file_magic(b"", ".txt")
    with pytest.raises(HTTPException):
        validate_file_magic(b"fake", ".pdf")
    with pytest.raises(HTTPException):
        validate_file_magic(b"fake", ".docx")
