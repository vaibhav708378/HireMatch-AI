"""Skill extraction and skill gap analysis routes."""

from __future__ import annotations

from collections import Counter
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db, parse_object_id
from app.security import get_current_user, require_candidate_user
from src.skill_extractor import RECRUITMENT_SKILL_CATEGORIES, get_display_name, get_skill_taxonomy
from src.skill_gap_analyzer import build_career_roadmap, build_skill_gap_report
from src.career_assistant import personalize_career_roadmap

router = APIRouter(prefix="/skills", tags=["Skills"], dependencies=[Depends(require_candidate_user)])


@router.get("/taxonomy")
def skill_taxonomy(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _ = current_user
    return {"taxonomy": get_skill_taxonomy(), "recruitment_categories": list(RECRUITMENT_SKILL_CATEGORIES)}


@router.get("/extracted")
def get_extracted_skills(
    resume_id: str | None = Query(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    query: dict[str, Any] = {"user_id": current_user["id"]}
    if resume_id:
        try:
            query["_id"] = parse_object_id(resume_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid resume_id.") from exc

    resumes = list(
        db["resumes"].find(
            query,
            {"filename": 1, "technical_skills": 1, "skills": 1, "categorized_skills": 1},
        )
    )
    if resume_id and not resumes:
        raise HTTPException(status_code=404, detail="Resume not found.")

    freq: Counter[str] = Counter()
    by_category: dict[str, set[str]] = {}
    for res in resumes:
        for sk in res.get("skills", []):
            freq[sk] += 1
        for cat, items in (res.get("categorized_skills") or {}).items():
            bucket = by_category.setdefault(cat, set())
            bucket.update(items)

    return {
        "total_resumes_scanned": len(resumes),
        "total_unique_skills": len(freq),
        "skills": [
            {"key": k, "name": get_display_name(k), "resume_count": count}
            for k, count in freq.most_common()
        ],
        "categorized_skills": {cat: sorted(vals) for cat, vals in by_category.items()},
        "proficiency_note": (
            "Extracted skills represent mentions found in resume text. "
            "Presence of a skill does not automatically verify professional proficiency."
        ),
    }


@router.get("/gap/{analysis_id}")
def get_skill_gap(
    analysis_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(analysis_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid analysis_id.") from exc

    analysis = db["analyses"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not analysis:
        raise HTTPException(status_code=404, detail="Match analysis not found.")

    report = build_skill_gap_report(
        matched_skills=analysis.get("matched_skills", []),
        missing_skills=analysis.get("missing_skills", []),
        related_skills=analysis.get("related_skills", []),
        missing_preferred_skills=analysis.get("missing_preferred_skills", []),
        job_title=analysis.get("job_title", "target role"),
    )
    return {
        "analysis_id": analysis_id,
        "resume_filename": analysis.get("resume_filename"),
        "company": analysis.get("company"),
        "gap_analysis": report,
    }


@router.get("/roadmap/{analysis_id}")
def get_career_roadmap(
    analysis_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(analysis_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid analysis_id.") from exc
    analysis = db["analyses"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not analysis:
        raise HTTPException(status_code=404, detail="Match analysis not found.")
    gap_report = build_skill_gap_report(
        matched_skills=analysis.get("matched_skills", []),
        missing_skills=analysis.get("missing_skills", []),
        related_skills=analysis.get("related_skills", []),
        missing_preferred_skills=analysis.get("missing_preferred_skills", []),
        job_title=analysis.get("job_title", "target role"),
    )
    settings = get_settings()
    roadmap = build_career_roadmap(gap_report)
    roadmap = personalize_career_roadmap(
        roadmap,
        llm_provider=settings.llm_provider,
        llm_api_key=settings.llm_api_key,
        llm_model=settings.llm_model,
    )
    return {"analysis_id": analysis_id, "roadmap": roadmap}
