"""Candidate ranking module built on the HireMatch-AI matching engine."""

from __future__ import annotations

from typing import Any

from src.job_matcher import match_resume_to_job


def rank_candidates(
    candidates: list[dict[str, Any]],
    job_description: str,
    required_skills: list[str],
    text_weight: float = 0.4,
    skill_weight: float = 0.6,
) -> list[dict[str, Any]]:
    """Rank candidates against a job description with configurable weights."""
    total_weight = text_weight + skill_weight
    if total_weight <= 0:
        tw, sw = 0.4, 0.6
    else:
        tw, sw = text_weight / total_weight, skill_weight / total_weight

    ranked_candidates: list[dict[str, Any]] = []

    for candidate in candidates:
        result = match_resume_to_job(
            resume_text=candidate.get("resume_text", ""),
            job_description=job_description,
            resume_skills=candidate.get("skills", []),
            required_skills=required_skills,
        )

        text_score = result["text_similarity_score"]
        skill_score = result["skill_match_percentage"]
        overall_score = (text_score * tw) + (skill_score * sw)

        ranked_candidates.append(
            {
                "name": candidate.get("name", "Unknown"),
                "overall_match_score": round(overall_score, 2),
                "text_similarity_score": text_score,
                "skill_match_percentage": skill_score,
                "missing_skills": result["missing_skills"],
                "weights_used": {
                    "text_similarity": round(tw * 100, 1),
                    "skill_match": round(sw * 100, 1),
                },
            }
        )

    ranked_candidates.sort(
        key=lambda item: item["overall_match_score"],
        reverse=True,
    )

    for rank, candidate in enumerate(ranked_candidates, start=1):
        candidate["rank"] = rank

    return ranked_candidates
