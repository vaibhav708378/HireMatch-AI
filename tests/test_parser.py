"""Unit tests for resume parsing (PDF, DOCX, TXT) and structured extraction."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.resume_parser import (
    ResumeExtractionError,
    extract_phone_numbers,
    parse_resume,
    parse_resume_text,
)
from tests.conftest import build_docx_bytes, build_minimal_pdf


SAMPLE_FULL_RESUME = """Aarav Sharma
Email: aarav.sharma@example.com
Phone: +91 9876543210
https://github.com/aaravsharma
https://linkedin.com/in/aaravsharma

PROFESSIONAL SUMMARY
Computer Science Engineering student interested in backend engineering and machine learning.

TECHNICAL SKILLS
Programming Languages: Python, Java, C++
Frameworks: FastAPI, React, Pandas, NumPy, Scikit-learn
Databases: MongoDB, PostgreSQL, SQL
Tools: Git, GitHub, Docker

EDUCATION
Bachelor of Technology in Computer Science
Pune Institute of Technology, 2022 - 2026

INTERNSHIPS
Software Engineering Intern at TechNova Labs (2025 - 2025)

WORK EXPERIENCE
2 years of experience working on Python APIs and data analysis projects.

PROJECTS
AI Resume Matcher - Built REST API using FastAPI, MongoDB, and React.
Sales Forecasting - Applied Pandas and Scikit-learn regression models.

CERTIFICATIONS
AWS Certified Cloud Practitioner
"""


def test_parse_txt_resume_all_fields(tmp_path: Path):
    file_path = tmp_path / "aarav.txt"
    file_path.write_text(SAMPLE_FULL_RESUME, encoding="utf-8")

    parsed = parse_resume(file_path)

    assert parsed["full_name"] == "Aarav Sharma"
    assert parsed["primary_email"] == "aarav.sharma@example.com"
    assert "+91 9876543210" in parsed["primary_phone"]
    assert "Python" in parsed["programming_languages"]
    assert "FastAPI" in parsed["frameworks_and_libraries"]
    assert "MongoDB" in parsed["databases"]
    assert "PostgreSQL" in parsed["databases"]
    assert len(parsed["education"]) >= 1
    assert len(parsed["internships"]) >= 1
    assert len(parsed["projects"]) >= 2
    assert len(parsed["certifications"]) >= 1
    assert parsed["experience_info"]["stated_years"] == 2.0
    assert any("github.com" in lk for lk in parsed["links"])


def test_parse_docx_with_tables(tmp_path: Path):
    data = build_docx_bytes(
        lines=["Priya Nair", "priya@example.com", "SKILLS"],
        table_rows=[["Languages", "Python, JavaScript"], ["Databases", "MySQL, Redis"]],
    )
    path = tmp_path / "priya.docx"
    path.write_bytes(data)

    parsed = parse_resume(path)
    assert parsed["full_name"] == "Priya Nair"
    assert "python" in parsed["skills"]
    assert "javascript" in parsed["skills"]
    assert "mysql" in parsed["skills"]
    assert "redis" in parsed["skills"]


def test_parse_valid_pdf(tmp_path: Path):
    pdf_bytes = build_minimal_pdf(
        "Rohan Verma\n"
        "Email: rohan@example.com\n"
        "Phone: +91 9123456789\n"
        "SKILLS\n"
        "Python, SQL, FastAPI, MongoDB, Docker\n"
        "EDUCATION\n"
        "Bachelor of Engineering in Computer Science\n"
    )
    path = tmp_path / "rohan.pdf"
    path.write_bytes(pdf_bytes)

    parsed = parse_resume(path)
    assert parsed["full_name"] == "Rohan Verma"
    assert parsed["primary_email"] == "rohan@example.com"
    assert "fastapi" in parsed["skills"]
    assert "docker" in parsed["skills"]


def test_corrupted_pdf_raises_extraction_error(tmp_path: Path):
    bad = tmp_path / "corrupt.pdf"
    bad.write_bytes(b"%PDF-1.4\nnot valid pdf body")
    with pytest.raises(ResumeExtractionError):
        parse_resume(bad)


def test_corrupted_docx_raises_extraction_error(tmp_path: Path):
    bad = tmp_path / "corrupt.docx"
    bad.write_bytes(b"PK\x03\x04corrupted")
    with pytest.raises(ResumeExtractionError):
        parse_resume(bad)


def test_unsupported_extension_raises_value_error(tmp_path: Path):
    bad = tmp_path / "resume.exe"
    bad.write_text("hi", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported"):
        parse_resume(bad)


def test_missing_fields_are_not_fabricated():
    parsed = parse_resume_text("Python and SQL developer focusing on backend systems.")
    assert parsed["primary_email"] is None
    assert parsed["primary_phone"] is None
    assert parsed["education"] == []
    assert parsed["certifications"] == []
    assert parsed["experience_info"]["stated_years"] is None


def test_phone_regex_rejects_year_ranges():
    phones = extract_phone_numbers("Education: JSPM University 2024 - 2028")
    assert phones == []


def test_existing_sample_docx_parses():
    sample = Path("data/sample_resumes/sample_resume.docx")
    if sample.exists():
        parsed = parse_resume(sample)
        assert parsed["name"] == "VAIBHAV PATIL"
        assert "python" in parsed["skills"]
        assert "scikit-learn" in parsed["skills"]
