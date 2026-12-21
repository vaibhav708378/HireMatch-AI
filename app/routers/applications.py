"""Private Application Tracker CRUD routes with search, filter, sort, and history."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import ApplicationCreateRequest, ApplicationUpdateRequest
from app.security import get_current_user, require_candidate_user

router = APIRouter(prefix="/applications", tags=["Applications"], dependencies=[Depends(require_candidate_user)])

ALL_STATUSES = ["Interested", "Applied", "Assessment", "Interview", "Rejected", "Offer"]


def _status_counts(user_id: str, db: Database) -> dict[str, int]:
    counts = {st: 0 for st in ALL_STATUSES}
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$group": {"_id": "$status", "count": {"$sum": 1}}},
    ]
    for row in db["applications"].aggregate(pipeline):
        if row["_id"] in counts:
            counts[row["_id"]] = int(row["count"])
    return counts


@router.post("", status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    match_score = payload.match_score
    job_desc = payload.job_description

    # Optional cross-check ownership when referencing job_id / analysis_id
    if payload.job_id:
        try:
            job_oid = parse_object_id(payload.job_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid job_id.") from exc
        job_doc = db["jobs"].find_one({"_id": job_oid, "user_id": current_user["id"]})
        if not job_doc:
            raise HTTPException(status_code=404, detail="Referenced job not found.")
        if not job_desc:
            job_desc = job_doc.get("job_description", "")

    if payload.analysis_id:
        try:
            an_oid = parse_object_id(payload.analysis_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid analysis_id.") from exc
        an_doc = db["analyses"].find_one({"_id": an_oid, "user_id": current_user["id"]})
        if not an_doc:
            raise HTTPException(status_code=404, detail="Referenced analysis not found.")
        if match_score is None:
            match_score = an_doc.get("overall_match_score")

    doc = {
        "user_id": current_user["id"],
        "job_id": payload.job_id,
        "analysis_id": payload.analysis_id,
        "company": payload.company.strip(),
        "job_title": payload.job_title.strip(),
        "location": payload.location.strip(),
        "job_description": job_desc,
        "status": payload.status,
        "application_date": payload.application_date or now.strftime("%Y-%m-%d"),
        "notes": payload.notes.strip(),
        "job_url": payload.job_url.strip(),
        "match_score": match_score,
        "history": [
            {
                "status": payload.status,
                "timestamp": now.isoformat(),
                "note": "Application record created.",
            }
        ],
        "created_at": now,
        "updated_at": now,
    }
    res = db["applications"].insert_one(doc)
    doc["_id"] = res.inserted_id
    return {
        "message": "Application saved successfully.",
        "application": serialize_doc(doc),
    }


@router.get("")
def list_applications(
    status_filter: str = Query(default="", alias="status"),
    search: str = Query(default="", max_length=120),
    sort_by: Literal["updated_at", "created_at", "application_date", "company", "match_score"] = "updated_at",
    sort_order: Literal["asc", "desc"] = "desc",
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    query: dict[str, Any] = {"user_id": current_user["id"]}
    if status_filter and status_filter in ALL_STATUSES:
        query["status"] = status_filter
    if search.strip():
        safe = re.escape(search.strip())
        query["$or"] = [
            {"company": {"$regex": safe, "$options": "i"}},
            {"job_title": {"$regex": safe, "$options": "i"}},
            {"location": {"$regex": safe, "$options": "i"}},
            {"notes": {"$regex": safe, "$options": "i"}},
        ]

    total = db["applications"].count_documents(query)
    direction = ASCENDING if sort_order == "asc" else DESCENDING
    skip = (page - 1) * limit
    cursor = (
        db["applications"]
        .find(query)
        .sort(sort_by, direction)
        .skip(skip)
        .limit(limit)
    )
    items = [serialize_doc(doc) for doc in cursor]
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
        "status_counts": _status_counts(current_user["id"], db),
    }


@router.get("/{application_id}")
def get_application(
    application_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(application_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid application_id.") from exc

    doc = db["applications"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Application not found.")
    return {"application": serialize_doc(doc)}


@router.put("/{application_id}")
def update_application(
    application_id: str,
    payload: ApplicationUpdateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(application_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid application_id.") from exc

    existing = db["applications"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not existing:
        raise HTTPException(status_code=404, detail="Application not found.")

    now = datetime.now(timezone.utc)
    updates: dict[str, Any] = {"updated_at": now}
    for field in ("company", "job_title", "location", "job_description", "application_date", "notes", "job_url"):
        val = getattr(payload, field)
        if val is not None:
            updates[field] = val.strip() if isinstance(val, str) else val

    push_ops: dict[str, Any] = {}
    if payload.status is not None and payload.status != existing.get("status"):
        updates["status"] = payload.status
        push_ops["history"] = {
            "status": payload.status,
            "previous_status": existing.get("status"),
            "timestamp": now.isoformat(),
            "note": f"Status updated from {existing.get('status')} to {payload.status}.",
        }

    mongo_update: dict[str, Any] = {"$set": updates}
    if push_ops:
        mongo_update["$push"] = push_ops

    db["applications"].update_one({"_id": oid, "user_id": current_user["id"]}, mongo_update)
    updated = db["applications"].find_one({"_id": oid, "user_id": current_user["id"]})
    return {
        "message": "Application updated successfully.",
        "application": serialize_doc(updated),
    }


@router.delete("/{application_id}")
def delete_application(
    application_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, str]:
    try:
        oid = parse_object_id(application_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid application_id.") from exc

    res = db["applications"].delete_one({"_id": oid, "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Application not found.")
    return {"message": "Application deleted successfully."}
