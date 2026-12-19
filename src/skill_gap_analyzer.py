"""Dedicated Skill Gap Analysis and ethical upskilling recommendations."""

from __future__ import annotations

from typing import Any

from src.skill_extractor import SKILL_TO_CATEGORY, get_display_name, normalize_skill

CATEGORY_LEARNING_GUIDANCE: dict[str, str] = {
    "Programming Languages": "Work through core syntax, data structures, and build a small CLI or backend module to gain hands-on fluency.",
    "Web Development": "Build a deployed end-to-end feature (CRUD UI or REST endpoint) and publish clean source code on GitHub.",
    "Data Science": "Complete a reproducible notebook project using a real public dataset, documenting feature prep and evaluation metrics.",
    "Databases": "Practice schema design, indexing, and common query patterns in a local database instance and integrate it into an app.",
    "AI and NLP": "Implement a focused prototype (classification, extraction, or retrieval) with clear evaluation metrics and error analysis.",
    "Cloud and Tools": "Containerize or deploy an existing personal project, configure version-controlled workflows, and document setup steps.",
    "Testing and Engineering": "Add automated unit/integration tests and apply modular engineering practices to an existing repository.",
}


def build_skill_gap_report(
    matched_skills: list[str],
    missing_skills: list[str],
    related_skills: list[dict[str, Any]],
    missing_preferred_skills: list[str] | None = None,
    job_title: str = "target role",
) -> dict[str, Any]:
    """Generate actionable, honest skill-gap recommendations.

    Never suggests fabricating or claiming skills the candidate does not possess.
    """
    related_lookup = {
        normalize_skill(item.get("missing_skill_key") or item.get("missing_skill", "")): item
        for item in related_skills
    }

    recommendations: list[dict[str, Any]] = []
    for skill in missing_skills:
        key = normalize_skill(skill)
        display = get_display_name(skill)
        category = SKILL_TO_CATEGORY.get(key, "General Technical")
        related_info = related_lookup.get(key)

        priority = "High"
        if related_info:
            related_names = ", ".join(related_info.get("related_candidate_skills", []))
            rationale = (
                f"You already list {related_names}, which gives you transferable context. "
                f"Focus on learning {display}-specific workflows and build a small project demonstrating it."
            )
            priority = "Medium"
        else:
            rationale = (
                f"{display} appears as a required skill for {job_title} and was not detected in your resume."
            )

        action_steps = [
            f"Study fundamentals of {display} ({CATEGORY_LEARNING_GUIDANCE.get(category, 'build hands-on familiarity')})",
            f"Create a practical mini-project applying {display} and document what you genuinely built.",
            f"Only add {display} to your resume after completing real coursework, projects, or work experience with it.",
        ]

        recommendations.append(
            {
                "skill": display,
                "category": category,
                "priority": priority,
                "has_transferable_skills": bool(related_info),
                "transferable_from": related_info.get("related_candidate_skills", []) if related_info else [],
                "reason": rationale,
                "action_steps": action_steps,
            }
        )

    # Sort High priority first
    recommendations.sort(key=lambda r: (0 if r["priority"] == "High" else 1, r["skill"]))

    preferred_notes = [
        {
            "skill": get_display_name(s),
            "priority": "Optional",
            "category": SKILL_TO_CATEGORY.get(normalize_skill(s), "General Technical"),
            "suggestion": f"Nice-to-have skill for {job_title}. Consider exploring after covering core gaps.",
        }
        for s in (missing_preferred_skills or [])
    ]

    total_req = len(matched_skills) + len(missing_skills)
    coverage = round((len(matched_skills) / total_req) * 100.0, 2) if total_req else 0.0

    return {
        "job_title": job_title,
        "coverage_percentage": coverage,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "related_skills": related_skills,
        "preferred_skill_gaps": preferred_notes,
        "recommendations": recommendations,
        "summary": (
            f"Matched {len(matched_skills)} of {total_req} required skills "
            f"({coverage}% direct coverage), with {len(related_skills)} gap(s) supported "
            f"by transferable skills."
            if total_req
            else "No explicit required skills were detected in the job description."
        ),
        "integrity_note": (
            "Recommendations strictly focus on genuine learning and project building. "
            "Never add skills or experience to a resume that you do not actually possess."
        ),
    }
