"""Explainable ATS compatibility estimate based on resume structure and keywords."""

from __future__ import annotations

from typing import Any

from src.job_analyzer import analyze_job_description
from src.skill_extractor import get_display_name


def analyze_ats_compatibility(resume: dict[str, Any], job_description: str = "") -> dict[str, Any]:
    sections = set(resume.get("sections_detected", []))
    checks = {
        "contact_information": bool(resume.get("primary_email") or resume.get("email")),
        "skills_section": "skills" in sections or bool(resume.get("skills")),
        "experience_or_projects": bool(resume.get("work_experience") or resume.get("internships") or resume.get("projects")),
        "education_section": "education" in sections or bool(resume.get("education")),
        "professional_summary": "summary" in sections,
        "profile_links": bool(resume.get("links")),
    }
    structural_score = round(sum(checks.values()) / len(checks) * 100, 1)
    contact_score = round((bool(resume.get("primary_email") or resume.get("email")) * 60) + (bool(resume.get("primary_phone") or resume.get("phone")) * 40), 1)
    word_count = int(resume.get("word_count", len((resume.get("resume_text") or "").split())))
    if 300 <= word_count <= 1000:
        length_score = 100.0
    elif word_count < 300:
        length_score = round(max(20.0, word_count / 300 * 100), 1)
    else:
        length_score = round(max(25.0, 100 - (word_count - 1000) / 25), 1)

    warnings = resume.get("extraction_warnings", [])
    parseability_score = max(0.0, 100.0 - min(60.0, len(warnings) * 15.0)) if word_count else 0.0
    keyword_score: float | None = None
    matched_keywords: list[str] = []
    missing_keywords: list[str] = []
    if job_description.strip():
        job = analyze_job_description(job_description, job_title="Target Role")
        required = job.get("required_skills", [])
        resume_skills = set(resume.get("skills", []))
        matched_keys = [skill for skill in required if skill in resume_skills]
        missing_keys = [skill for skill in required if skill not in resume_skills]
        matched_keywords = [get_display_name(skill) for skill in matched_keys]
        missing_keywords = [get_display_name(skill) for skill in missing_keys]
        keyword_score = round((len(matched_keys) / len(required) * 100.0) if required else 50.0, 1)
        overall = 0.35 * structural_score + 0.15 * contact_score + 0.15 * length_score + 0.10 * parseability_score + 0.25 * keyword_score
    else:
        overall = 0.48 * structural_score + 0.22 * contact_score + 0.18 * length_score + 0.12 * parseability_score

    findings = []
    if not checks["contact_information"]:
        findings.append("Add a clearly labeled email address so contact details parse reliably.")
    if not checks["experience_or_projects"]:
        findings.append("Add a work experience, internship, or projects section if applicable.")
    if not checks["skills_section"]:
        findings.append("Add a clearly labeled skills section with relevant technologies.")
    if word_count < 300:
        findings.append("The extracted resume text is short. Check that the document is complete and text based.")
    if missing_keywords:
        findings.append("If accurate, consider adding evidence for: " + ", ".join(missing_keywords[:8]) + ".")
    if warnings:
        findings.extend(warnings[:3])
    if not findings:
        findings.append("The resume has the core parseability signals checked here. Review formatting in the final document.")

    return {
        "ats_score": round(max(0.0, min(100.0, overall)), 1),
        "score_label": "estimated compatibility",
        "score_breakdown": {"structure": structural_score, "contact": contact_score, "length": length_score, "text_extraction": parseability_score, "job_keyword_coverage": keyword_score},
        "checks": checks,
        "word_count": word_count,
        "matched_job_keywords": matched_keywords,
        "missing_job_keywords": missing_keywords,
        "recommendations": findings,
        "method": "Weighted document structure, contact, text extraction, length, and optional job skill coverage. This is a heuristic estimate, not a score from a specific ATS vendor.",
    }
