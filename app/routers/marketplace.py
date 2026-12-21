"""Candidate job discovery, recommendations, saved jobs, and applications."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import PublishedJobApplicationRequest
from app.security import get_current_user, require_role
from src.job_matcher import compute_detailed_match

router = APIRouter(prefix="/marketplace", tags=["Job Marketplace"])


@router.get("/jobs")
def browse_jobs(
    search: str = Query(default="", max_length=120),
    location: str = Query(default="", max_length=140),
    remote_only: bool = False,
    resume_id: str | None = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    require_role(current_user, "candidate")
    query: dict[str, Any] = {"status": "published"}
    if search.strip():
        value = re.escape(search.strip())
        query["$or"] = [{field: {"$regex": value, "$options": "i"}} for field in ("job_title", "company", "job_description")]
    if location.strip():
        query["location"] = {"$regex": re.escape(location.strip()), "$options": "i"}
    if remote_only:
        query["is_remote"] = True

    resume = None
    if resume_id:
        try:
            resume_oid = parse_object_id(resume_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid resume_id.") from exc
        resume = db["resumes"].find_one({"_id": resume_oid, "user_id": current_user["id"]})
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found.")

    total = db["recruiter_jobs"].count_documents(query)
    jobs = list(db["recruiter_jobs"].find(query).sort("created_at", DESCENDING).skip((page - 1) * limit).limit(limit))
    saved_ids = {d["job_id"] for d in db["saved_jobs"].find({"user_id": current_user["id"]}, {"job_id": 1})}
    applied_ids = {d["recruiter_job_id"] for d in db["applications"].find({"user_id": current_user["id"], "recruiter_job_id": {"$exists": True}}, {"recruiter_job_id": 1})}
    profile = db["user_profiles"].find_one({"user_id": current_user["id"]}) or {}
    settings = get_settings()
    weights = profile.get("scoring_weights") or settings.default_weights.as_percentages()
    items = []
    for job in jobs:
        item = serialize_doc(job) or {}
        item["saved"] = item["id"] in saved_ids
        item["applied"] = item["id"] in applied_ids
        if resume:
            match = compute_detailed_match(resume, job, weights=weights, enable_sentence_transformers=settings.enable_sentence_transformers, sentence_transformer_model=settings.sentence_transformer_model)
            item["match"] = {
                "score": match["overall_match_score"],
                "matched_skills": match["matched_skills"],
                "missing_skills": match["missing_skills"],
                "experience": match["experience_analysis"],
                "explanation": "Weighted resume and job comparison using skill coverage, semantic text similarity, experience, and education. This is decision support only.",
            }
        items.append(item)
    if resume:
        items.sort(key=lambda item: item.get("match", {}).get("score", 0), reverse=True)
    return {"items": items, "total": total, "page": page, "limit": limit, "pages": max(1, (total + limit - 1) // limit), "recommendations_enabled": resume is not None}


@router.get("/saved")
def list_saved_jobs(current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "candidate")
    saved = list(db["saved_jobs"].find({"user_id": current_user["id"]}).sort("created_at", DESCENDING))
    job_ids = [entry.get("job_id") for entry in saved]
    jobs = list(db["recruiter_jobs"].find({"_id": {"$in": [parse_object_id(i) for i in job_ids if i]}})) if job_ids else []
    by_id = {str(job["_id"]): serialize_doc(job) for job in jobs}
    return {"items": [by_id[job_id] for job_id in job_ids if job_id in by_id]}


@router.put("/jobs/{job_id}/save")
def save_job(job_id: str, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, str]:
    require_role(current_user, "candidate")
    try:
        oid = parse_object_id(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid job_id.") from exc
    job = db["recruiter_jobs"].find_one({"_id": oid, "status": "published"})
    if not job:
        raise HTTPException(status_code=404, detail="Published job not found.")
    db["saved_jobs"].update_one({"user_id": current_user["id"], "job_id": job_id}, {"$setOnInsert": {"user_id": current_user["id"], "job_id": job_id, "created_at": datetime.now(timezone.utc)}}, upsert=True)
    return {"message": "Job saved."}


@router.delete("/jobs/{job_id}/save")
def unsave_job(job_id: str, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, str]:
    require_role(current_user, "candidate")
    db["saved_jobs"].delete_one({"user_id": current_user["id"], "job_id": job_id})
    return {"message": "Saved job removed."}


@router.post("/jobs/{job_id}/apply", status_code=status.HTTP_201_CREATED)
def apply_to_job(job_id: str, payload: PublishedJobApplicationRequest, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "candidate")
    try:
        job_oid = parse_object_id(job_id)
        resume_oid = parse_object_id(payload.resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid job or resume identifier.") from exc
    job = db["recruiter_jobs"].find_one({"_id": job_oid, "status": "published"})
    if not job:
        raise HTTPException(status_code=404, detail="Published job not found.")
    resume = db["resumes"].find_one({"_id": resume_oid, "user_id": current_user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    existing = db["applications"].find_one({"user_id": current_user["id"], "recruiter_job_id": job_id})
    if existing:
        raise HTTPException(status_code=409, detail="You have already applied to this job.")
    now = datetime.now(timezone.utc)
    settings = get_settings()
    profile = db["user_profiles"].find_one({"user_id": current_user["id"]}) or {}
    match = compute_detailed_match(resume, job, weights=profile.get("scoring_weights"), enable_sentence_transformers=settings.enable_sentence_transformers, sentence_transformer_model=settings.sentence_transformer_model)
    doc = {"user_id": current_user["id"], "recruiter_job_id": job_id, "recruiter_id": job["recruiter_id"], "resume_id": payload.resume_id, "job_id": None, "analysis_id": None, "company": job["company"], "job_title": job["job_title"], "location": job.get("location", ""), "job_description": job["job_description"], "status": "Applied", "application_date": now.strftime("%Y-%m-%d"), "notes": payload.cover_note.strip(), "cover_note": payload.cover_note.strip(), "match_score": match["overall_match_score"], "matching_skills": match["matched_skills"], "missing_skills": match["missing_skills"], "history": [{"status": "Applied", "timestamp": now.isoformat(), "note": "Application submitted."}], "created_at": now, "updated_at": now}
    result = db["applications"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return {"message": "Application submitted successfully.", "application": serialize_doc(doc)}
