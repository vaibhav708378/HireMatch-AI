"""Job description analysis and storage routes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import JobAnalyzeRequest
from app.security import get_current_user, require_candidate_user
from src.job_analyzer import analyze_job_description

router = APIRouter(prefix="/jobs", tags=["Jobs"], dependencies=[Depends(require_candidate_user)])


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
def analyze_job(
    payload: JobAnalyzeRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        parsed = analyze_job_description(
            job_description=payload.job_description,
            job_title=payload.job_title,
            company=payload.company,
            location=payload.location,
            experience_required=payload.experience_required,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user["id"],
        **parsed,
        "created_at": now,
        "updated_at": now,
    }
    res = db["jobs"].insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"message": "Job description analyzed successfully.", "job": serialize_doc(doc)}


@router.get("")
def list_jobs(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    search: str = Query(default="", max_length=100),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    query: dict[str, Any] = {"user_id": current_user["id"]}
    if search.strip():
        escaped = search.strip()
        query["$or"] = [
            {"job_title": {"$regex": escaped, "$options": "i"}},
            {"company": {"$regex": escaped, "$options": "i"}},
            {"location": {"$regex": escaped, "$options": "i"}},
        ]

    total = db["jobs"].count_documents(query)
    skip = (page - 1) * limit
    cursor = db["jobs"].find(query).sort("created_at", DESCENDING).skip(skip).limit(limit)
    return {
        "items": [serialize_doc(doc) for doc in cursor],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
    }


@router.get("/{job_id}")
def get_job(
    job_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    doc = db["jobs"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Job analysis not found.")
    return {"job": serialize_doc(doc)}


@router.delete("/{job_id}")
def delete_job(
    job_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, str]:
    try:
        oid = parse_object_id(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    res = db["jobs"].delete_one({"_id": oid, "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Job analysis not found.")
    return {"message": "Job deleted successfully."}
