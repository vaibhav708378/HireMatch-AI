"""Recruiter company profile, job management, and applicant ranking."""

from __future__ import annotations

import csv
import io
import re
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from pymongo import DESCENDING
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import RecruiterJobCreateRequest, RecruiterJobUpdateRequest, RecruiterProfileUpdateRequest
from app.security import get_current_user, require_role, validate_safe_upload_path
from src.job_analyzer import analyze_job_description
from src.job_matcher import compute_detailed_match
from src.reranking_service import rerank_top_candidates
from src.learning_to_rank_service import apply_learning_to_ranker
from app.routers.resumes import _process_and_store_upload, _safe_delete_file

router = APIRouter(prefix="/recruiter", tags=["Recruiter Workspace"])


def _apply_candidate_rankers(
    job: dict[str, Any],
    candidates: list[dict[str, Any]],
    settings: Any,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    reranked, reranker_status = rerank_top_candidates(
        str(job.get("job_description", "")),
        candidates,
        enabled=settings.enable_cross_encoder,
        model_name=settings.cross_encoder_model,
        top_k=settings.cross_encoder_top_k,
        blend_weight=settings.cross_encoder_blend_weight,
    )
    ranked, learning_status = apply_learning_to_ranker(
        reranked,
        enabled=settings.enable_lightgbm_ranker,
        model_path=settings.lightgbm_model_path,
        minimum_validated_rows=settings.lightgbm_min_validated_rows,
    )
    for item in ranked:
        model_versions = dict(item.get("model_versions") or {})
        if reranker_status.get("applied"):
            model_versions["cross_encoder"] = reranker_status.get("model")
        if learning_status.get("applied"):
            model_versions["lightgbm_ranker"] = learning_status.get("model_version")
        if model_versions:
            item["model_versions"] = model_versions
    ranked.sort(key=lambda item: float(item.get("ranking_score", item.get("match_score", 0)) or 0), reverse=True)
    for index, item in enumerate(ranked, 1):
        item["rank"] = index
        item.pop("resume_text", None)
        item.pop("_ranking_resume_text", None)
    return ranked, reranker_status, learning_status


def _owned_job(job_id: str, recruiter_id: str, db: Database) -> dict[str, Any]:
    try:
        oid = parse_object_id(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid job_id.") from exc
    job = db["recruiter_jobs"].find_one({"_id": oid, "recruiter_id": recruiter_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job posting not found.")
    return job


@router.get("/profile")
def get_recruiter_profile(current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    profile = db["recruiter_profiles"].find_one({"user_id": current_user["id"]}) or {"user_id": current_user["id"], "company_name": "", "company_website": "", "industry": "", "company_size": "", "location": "", "bio": ""}
    return {"profile": serialize_doc(profile)}


@router.put("/profile")
def update_recruiter_profile(payload: RecruiterProfileUpdateRequest, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    updates = {k: (v.strip() if isinstance(v, str) else v) for k, v in payload.model_dump(exclude_none=True).items()}
    if "company_website" in updates and updates["company_website"] and not re.match(r"^https?://", updates["company_website"], re.I):
        raise HTTPException(status_code=422, detail="Company website must start with http:// or https://.")
    now = datetime.now(timezone.utc)
    updates["updated_at"] = now
    db["recruiter_profiles"].update_one({"user_id": current_user["id"]}, {"$set": updates, "$setOnInsert": {"user_id": current_user["id"], "company_name": "", "created_at": now}}, upsert=True)
    profile = db["recruiter_profiles"].find_one({"user_id": current_user["id"]})
    return {"message": "Company profile saved.", "profile": serialize_doc(profile)}


@router.get("/dashboard")
def recruiter_dashboard(current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    jobs = list(db["recruiter_jobs"].find({"recruiter_id": current_user["id"]}, {"job_title": 1, "company": 1, "status": 1, "created_at": 1}).sort("created_at", DESCENDING).limit(10))
    job_ids = [str(job["_id"]) for job in jobs]
    apps_query = {"recruiter_id": current_user["id"]}
    pipeline = [{"$match": apps_query}, {"$group": {"_id": "$status", "count": {"$sum": 1}}}]
    statuses = {row["_id"]: row["count"] for row in db["applications"].aggregate(pipeline)}
    return {"totals": {"jobs": db["recruiter_jobs"].count_documents({"recruiter_id": current_user["id"]}), "published_jobs": db["recruiter_jobs"].count_documents({"recruiter_id": current_user["id"], "status": "published"}), "applications": db["applications"].count_documents(apps_query), "status_counts": statuses}, "recent_jobs": [serialize_doc(job) for job in jobs], "open_job_ids": job_ids}


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_job(payload: RecruiterJobCreateRequest, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    profile = db["recruiter_profiles"].find_one({"user_id": current_user["id"]}) or {}
    company = payload.company.strip() or profile.get("company_name", "")
    try:
        analyzed = analyze_job_description(payload.job_description, payload.job_title, company, payload.location, payload.experience_required)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    now = datetime.now(timezone.utc)
    doc = {"recruiter_id": current_user["id"], "created_by": current_user["id"], **analyzed, "employment_type": payload.employment_type, "is_remote": payload.is_remote, "salary_range": payload.salary_range.strip(), "status": payload.status, "created_at": now, "updated_at": now}
    result = db["recruiter_jobs"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return {"message": "Job posting created.", "job": serialize_doc(doc)}


@router.get("/jobs")
def list_recruiter_jobs(status_filter: str = Query(default="", alias="status"), current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    query: dict[str, Any] = {"recruiter_id": current_user["id"]}
    if status_filter in {"draft", "published", "closed"}:
        query["status"] = status_filter
    docs = list(db["recruiter_jobs"].find(query).sort("created_at", DESCENDING))
    items = []
    for doc in docs:
        item = serialize_doc(doc) or {}
        item["application_count"] = db["applications"].count_documents({"recruiter_job_id": item["id"]})
        items.append(item)
    return {"items": items}


@router.put("/jobs/{job_id}")
def update_job(job_id: str, payload: RecruiterJobUpdateRequest, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    existing = _owned_job(job_id, current_user["id"], db)
    updates = {k: (v.strip() if isinstance(v, str) else v) for k, v in payload.model_dump(exclude_none=True).items()}
    if "job_description" in updates or "job_title" in updates or "company" in updates or "location" in updates or "experience_required" in updates:
        merged = {**existing, **updates}
        try:
            analyzed = analyze_job_description(merged["job_description"], merged["job_title"], merged["company"], merged.get("location", ""), merged.get("experience_required", ""))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        updates.update(analyzed)
    updates["updated_at"] = datetime.now(timezone.utc)
    db["recruiter_jobs"].update_one({"_id": existing["_id"], "recruiter_id": current_user["id"]}, {"$set": updates})
    return {"message": "Job posting updated.", "job": serialize_doc(db["recruiter_jobs"].find_one({"_id": existing["_id"]}))}


@router.delete("/jobs/{job_id}")
def close_job(job_id: str, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, str]:
    require_role(current_user, "recruiter")
    existing = _owned_job(job_id, current_user["id"], db)
    db["recruiter_jobs"].update_one({"_id": existing["_id"], "recruiter_id": current_user["id"]}, {"$set": {"status": "closed", "updated_at": datetime.now(timezone.utc)}})
    return {"message": "Job posting closed. Existing applications remain available."}


@router.get("/jobs/{job_id}/candidates")
def rank_job_candidates(job_id: str, status_filter: str = Query(default="", alias="status"), current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    job = _owned_job(job_id, current_user["id"], db)
    query: dict[str, Any] = {"recruiter_job_id": job_id, "recruiter_id": current_user["id"]}
    if status_filter:
        query["status"] = status_filter
    applications = list(db["applications"].find(query).sort("created_at", DESCENDING))
    settings = get_settings()
    ranked = []
    for application in applications:
        try:
            resume = db["resumes"].find_one({"_id": parse_object_id(application["resume_id"]), "user_id": application["user_id"]})
        except (KeyError, ValueError):
            resume = None
        if not resume:
            continue
        match = compute_detailed_match(resume, job, weights=settings.default_weights.as_percentages(), enable_sentence_transformers=settings.enable_sentence_transformers, sentence_transformer_model=settings.sentence_transformer_model)
        user = db["users"].find_one({"_id": parse_object_id(application["user_id"])}, {"full_name": 1, "email": 1})
        ranked.append({"application_id": str(application["_id"]), "candidate_id": application["user_id"], "candidate_name": (user or {}).get("full_name") or resume.get("candidate_name") or "Candidate", "candidate_email": (user or {}).get("email", ""), "resume_id": application["resume_id"], "resume_filename": resume.get("filename", "Resume"), "applied_at": application.get("created_at"), "status": application.get("status", "Applied"), "match_score": match["overall_match_score"], "overall_match_score": match["overall_match_score"], "model_versions": match.get("model_versions", {}), "skill_alignment_score": match["skill_alignment_score"], "semantic_similarity_score": match["semantic_similarity_score"], "experience_alignment_score": match["experience_alignment_score"], "education_alignment_score": match["education_alignment_score"], "matched_skills": match["matched_skills"], "missing_skills": match["missing_skills"], "related_skills": match["related_skills"], "score_contributions": match["score_contributions"], "experience_analysis": match["experience_analysis"], "education_analysis": match["education_analysis"], "resume_text": resume.get("resume_text", ""), "explanation": "Ranked using job skill coverage, resume text similarity, experience, and education. Review the source resume and never use this score as an automatic rejection rule."})
    ranked, reranker_status, learning_status = _apply_candidate_rankers(job, ranked, settings)
    for item in ranked:
        if item.get("ranking_method") == "explainable_matcher":
            item["ranking_explanation"] = item["explanation"]
    score_label = (
        learning_status.get("score_label") if learning_status.get("applied")
        else "combined compatibility score (0–100; not a hiring probability)" if reranker_status.get("applied")
        else "explainable compatibility score (0–100; not a hiring probability)"
    )
    return {"job": {"id": str(job["_id"]), "job_title": job["job_title"], "company": job["company"]}, "candidates": ranked, "total": len(ranked), "reranking": reranker_status, "learning_to_rank": learning_status, "score_label": score_label, "decision_support_notice": "Ranking is explainable decision support only; it must not replace human review."}


@router.get("/jobs/{job_id}/candidates/{application_id}/resume")
def review_candidate_resume(
    job_id: str,
    application_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> FileResponse:
    """Stream the source resume only to the recruiter owning this job application."""
    require_role(current_user, "recruiter")
    _owned_job(job_id, current_user["id"], db)
    try:
        application_oid = parse_object_id(application_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid application_id.") from exc
    application = db["applications"].find_one(
        {
            "_id": application_oid,
            "recruiter_id": current_user["id"],
            "recruiter_job_id": job_id,
        }
    )
    if not application:
        raise HTTPException(status_code=404, detail="Candidate application not found.")
    try:
        resume_oid = parse_object_id(application.get("resume_id", ""))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Candidate resume not found.") from exc
    resume = db["resumes"].find_one(
        {"_id": resume_oid, "user_id": application.get("user_id")},
        {"stored_filename": 1, "filename": 1, "file_extension": 1},
    )
    if not resume or not resume.get("stored_filename"):
        raise HTTPException(status_code=404, detail="Candidate resume file is unavailable.")
    path = validate_safe_upload_path(get_settings().upload_dir, resume["stored_filename"])
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Candidate resume file is unavailable.")
    media_type = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".txt": "text/plain; charset=utf-8",
    }.get(resume.get("file_extension", ""), "application/octet-stream")
    return FileResponse(
        path=path,
        filename=resume.get("filename") or "resume",
        media_type=media_type,
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.post("/jobs/{job_id}/screen", status_code=status.HTTP_201_CREATED)
async def bulk_screen_resumes(
    job_id: str,
    files: list[UploadFile] = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Parse and rank up to 20 recruiter-supplied resumes against an owned job."""
    require_role(current_user, "recruiter")
    job = _owned_job(job_id, current_user["id"], db)
    if not files:
        raise HTTPException(status_code=422, detail="Upload at least one resume.")
    if len(files) > 20:
        raise HTTPException(status_code=413, detail="Upload up to 20 resumes per screening batch.")
    settings = get_settings()
    results = []
    errors = []
    for upload in files:
        stored_filename = None
        try:
            filename, stored_filename, _file_hash, size, resume = await _process_and_store_upload(upload)
            match = compute_detailed_match(resume, job, weights=settings.default_weights.as_percentages(), enable_sentence_transformers=settings.enable_sentence_transformers, sentence_transformer_model=settings.sentence_transformer_model)
            now = datetime.now(timezone.utc)
            screening = {
                "recruiter_id": current_user["id"],
                "job_id": job_id,
                "filename": filename,
                "file_size_bytes": size,
                "candidate_name": resume.get("candidate_name", "Not detected"),
                "email": resume.get("primary_email"),
                "skills": resume.get("skills", []),
                "education": resume.get("education", []),
                "experience_info": resume.get("experience_info", {}),
                "overall_match_score": match["overall_match_score"],
                "match_score": match["overall_match_score"],
                "model_versions": match.get("model_versions", {}),
                "skill_alignment_score": match["skill_alignment_score"],
                "semantic_similarity_score": match["semantic_similarity_score"],
                "experience_alignment_score": match["experience_alignment_score"],
                "education_alignment_score": match["education_alignment_score"],
                "matched_skills": match["matched_skills"],
                "missing_skills": match["missing_skills"],
                "related_skills": match["related_skills"],
                "score_contributions": match["score_contributions"],
                "experience_analysis": match["experience_analysis"],
                "education_analysis": match["education_analysis"],
                "ranking_explanation": "Weighted skill, text, experience, and education comparison; review the resume and use human judgment.",
                "resume_text": resume.get("resume_text", ""),
                "created_at": now,
            }
            results.append(screening)
        except HTTPException as exc:
            errors.append({"filename": upload.filename or "resume", "detail": exc.detail})
        except Exception as exc:
            logger.exception("Bulk resume screening failed for one file (%s)", type(exc).__name__)
            errors.append({"filename": upload.filename or "resume", "detail": "Could not parse or score this file."})
        finally:
            if stored_filename:
                _safe_delete_file(stored_filename)
            await upload.close()
    results, reranker_status, learning_status = _apply_candidate_rankers(job, results, settings)
    serialized_results = []
    for item in results:
        item["overall_match_score"] = item.get("ranking_score", item["overall_match_score"])
        item["ranking_explanation"] = item.get("ranking_explanation", item["ranking_explanation"])
        inserted = db["recruiter_screenings"].insert_one(item)
        item["_id"] = inserted.inserted_id
        serialized_results.append(serialize_doc(item))
    score_label = (
        learning_status.get("score_label") if learning_status.get("applied")
        else "combined compatibility score (0–100; not a hiring probability)" if reranker_status.get("applied")
        else "explainable compatibility score (0–100; not a hiring probability)"
    )
    return {"job_id": job_id, "screened": serialized_results, "errors": errors, "reranking": reranker_status, "learning_to_rank": learning_status, "score_label": score_label, "decision_support_notice": "This ranking must not be used for automatic rejection and excludes demographic or protected-characteristic features."}


@router.get("/jobs/{job_id}/screenings")
def list_bulk_screenings(job_id: str, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    _owned_job(job_id, current_user["id"], db)
    items = [serialize_doc(doc) for doc in db["recruiter_screenings"].find({"recruiter_id": current_user["id"], "job_id": job_id}).sort("overall_match_score", DESCENDING)]
    return {"items": items, "total": len(items)}


@router.patch("/applications/{application_id}/status")
def update_candidate_status(application_id: str, status_value: str = Query(..., alias="status", pattern="^(Applied|Assessment|Interview|Rejected|Offer)$"), current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "recruiter")
    try:
        oid = parse_object_id(application_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid application_id.") from exc
    application = db["applications"].find_one({"_id": oid, "recruiter_id": current_user["id"]})
    if not application:
        raise HTTPException(status_code=404, detail="Candidate application not found.")
    now = datetime.now(timezone.utc)
    db["applications"].update_one({"_id": oid, "recruiter_id": current_user["id"]}, {"$set": {"status": status_value, "updated_at": now}, "$push": {"history": {"status": status_value, "previous_status": application.get("status"), "timestamp": now.isoformat(), "note": "Status updated by recruiter."}}})
    return {"message": "Application status updated."}


@router.get("/jobs/{job_id}/candidates.csv")
def export_candidates_csv(job_id: str, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> Response:
    require_role(current_user, "recruiter")
    _owned_job(job_id, current_user["id"], db)
    rows = list(db["applications"].find({"recruiter_job_id": job_id, "recruiter_id": current_user["id"]}))
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["candidate_name", "candidate_email", "status", "match_score", "resume_id", "applied_at"])
    for row in rows:
        user = db["users"].find_one({"_id": parse_object_id(row["user_id"])}, {"full_name": 1, "email": 1})
        writer.writerow([(user or {}).get("full_name", "Candidate"), (user or {}).get("email", ""), row.get("status", "Applied"), row.get("match_score", ""), row.get("resume_id", ""), row.get("created_at", "")])
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="hirematch-candidates-{job_id}.csv"'})
