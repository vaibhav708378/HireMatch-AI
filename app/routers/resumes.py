"""Resume upload, parsing, preview, replace, and deletion routes."""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import ATSScoreRequest
from app.security import (
    ALLOWED_EXTENSIONS,
    get_current_user,
    require_candidate_user,
    sanitize_filename,
    validate_file_magic,
    validate_safe_upload_path,
)
from src.resume_parser import ResumeExtractionError, parse_resume
from src.ats_analyzer import analyze_ats_compatibility

logger = logging.getLogger("hirematch.resumes")
router = APIRouter(prefix="/resumes", tags=["Resumes"], dependencies=[Depends(require_candidate_user)])


@router.post("/ats-score")
def score_resume_ats(
    payload: ATSScoreRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(payload.resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid resume_id.") from exc
    resume = db["resumes"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    try:
        analysis = analyze_ats_compatibility(resume, payload.job_description or "")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"resume_id": payload.resume_id, "analysis": analysis}


def _safe_delete_file(stored_filename: str | None) -> None:
    if not stored_filename:
        return
    settings = get_settings()
    try:
        path = validate_safe_upload_path(settings.upload_dir, stored_filename)
        if path.exists() and path.is_file():
            path.unlink()
    except Exception as exc:
        logger.warning("Failed to delete uploaded file securely: %s", type(exc).__name__)


async def _process_and_store_upload(file: UploadFile) -> tuple[str, str, str, int, dict[str, Any]]:
    settings = get_settings()
    original_name = sanitize_filename(file.filename or "resume")
    ext = Path(original_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload a PDF, DOCX, or TXT file.",
        )

    content = await file.read()
    size_bytes = len(content)
    if size_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    if size_bytes > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    validate_file_magic(content, ext)

    file_hash = hashlib.sha256(content).hexdigest()
    stored_filename = f"{uuid4().hex}{ext}"
    file_path = validate_safe_upload_path(settings.upload_dir, stored_filename)
    file_path.write_bytes(content)

    try:
        parsed = parse_resume(file_path)
    except ResumeExtractionError as exc:
        _safe_delete_file(stored_filename)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        _safe_delete_file(stored_filename)
        logger.error("Unexpected resume parsing error: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Could not extract text from the uploaded resume. Please try another PDF, DOCX, or TXT file.",
        ) from exc

    return original_name, stored_filename, file_hash, size_bytes, parsed


def _build_resume_doc(
    user_id: str,
    original_name: str,
    stored_filename: str,
    file_hash: str,
    size_bytes: int,
    parsed: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    return {
        "user_id": user_id,
        "filename": original_name,
        "stored_filename": stored_filename,
        "file_extension": Path(original_name).suffix.lower(),
        "file_size_bytes": size_bytes,
        "file_hash": file_hash,
        "full_name": parsed.get("full_name"),
        "candidate_name": parsed.get("name", "Not detected"),
        "email": parsed.get("email", []),
        "primary_email": parsed.get("primary_email"),
        "phone": parsed.get("phone", []),
        "primary_phone": parsed.get("primary_phone"),
        "links": parsed.get("links", []),
        "summary": parsed.get("summary"),
        "skills": parsed.get("skills", []),
        "technical_skills": parsed.get("technical_skills", []),
        "skill_details": parsed.get("skill_details", []),
        "categorized_skills": parsed.get("categorized_display_skills", {}),
        "recruitment_skill_categories": parsed.get("recruitment_skill_categories", {}),
        "programming_languages": parsed.get("programming_languages", []),
        "frameworks_and_libraries": parsed.get("frameworks_and_libraries", []),
        "web_development": parsed.get("web_development", []),
        "data_science": parsed.get("data_science", []),
        "ai_and_nlp": parsed.get("ai_and_nlp", []),
        "databases": parsed.get("databases", []),
        "cloud_and_tools": parsed.get("cloud_and_tools", []),
        "education": parsed.get("education", []),
        "work_experience": parsed.get("work_experience", []),
        "experience_info": parsed.get("experience_info", {}),
        "entities": parsed.get("entities", {"organizations": [], "dates": [], "locations": []}),
        "model_versions": parsed.get("model_versions", {}),
        "internships": parsed.get("internships", []),
        "projects": parsed.get("projects", []),
        "certifications": parsed.get("certifications", []),
        "achievements": parsed.get("achievements", []),
        "sections_detected": parsed.get("sections_detected", []),
        "word_count": parsed.get("word_count", 0),
        "extraction_warnings": parsed.get("extraction_warnings", []),
        "detection_note": parsed.get("detection_note", ""),
        # Store single canonical resume_text copy only in the resumes collection
        "resume_text": parsed.get("resume_text", ""),
        "created_at": now,
        "updated_at": now,
    }


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    original_name, stored_filename, file_hash, size_bytes, parsed = (
        await _process_and_store_upload(file)
    )
    now = datetime.now(timezone.utc)
    doc = _build_resume_doc(
        current_user["id"],
        original_name,
        stored_filename,
        file_hash,
        size_bytes,
        parsed,
        now,
    )
    res = db["resumes"].insert_one(doc)
    doc["_id"] = res.inserted_id
    out = serialize_doc(doc)
    assert out is not None
    out.pop("stored_filename", None)
    return {"message": "Resume uploaded and analyzed successfully.", "resume": out}


@router.put("/{resume_id}/replace")
async def replace_resume(
    resume_id: str,
    file: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    existing = db["resumes"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not existing:
        raise HTTPException(status_code=404, detail="Resume not found.")

    original_name, stored_filename, file_hash, size_bytes, parsed = (
        await _process_and_store_upload(file)
    )
    now = datetime.now(timezone.utc)
    updated_doc = _build_resume_doc(
        current_user["id"],
        original_name,
        stored_filename,
        file_hash,
        size_bytes,
        parsed,
        existing.get("created_at", now),
    )
    updated_doc["updated_at"] = now

    db["resumes"].replace_one({"_id": oid, "user_id": current_user["id"]}, updated_doc)
    _safe_delete_file(existing.get("stored_filename"))

    updated_doc["_id"] = oid
    out = serialize_doc(updated_doc)
    assert out is not None
    out.pop("stored_filename", None)
    return {"message": "Resume replaced and re-analyzed successfully.", "resume": out}


@router.get("")
def list_resumes(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    query = {"user_id": current_user["id"]}
    total = db["resumes"].count_documents(query)
    skip = (page - 1) * limit
    cursor = (
        db["resumes"]
        .find(query, {"resume_text": 0, "stored_filename": 0})
        .sort("created_at", DESCENDING)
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
    }


@router.get("/{resume_id}")
def get_resume(
    resume_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    doc = db["resumes"].find_one(
        {"_id": oid, "user_id": current_user["id"]},
        {"stored_filename": 0},
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return {"resume": serialize_doc(doc)}


@router.delete("/{resume_id}")
def delete_resume(
    resume_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, str]:
    try:
        oid = parse_object_id(resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    doc = db["resumes"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Resume not found.")

    _safe_delete_file(doc.get("stored_filename"))
    db["resumes"].delete_one({"_id": oid, "user_id": current_user["id"]})
    return {"message": "Resume deleted successfully."}
