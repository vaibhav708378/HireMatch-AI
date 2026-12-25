"""Resume-Job matching engine routes, history, and report export."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import PlainTextResponse, Response
from pymongo import DESCENDING
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import CompareJobsRequest, MatchAnalyzeRequest
from app.security import get_current_user, require_candidate_user
from src.job_analyzer import analyze_job_description
from src.job_matcher import compute_detailed_match
from src.career_assistant import generate_compatibility_explanation
from src.report_generator import generate_match_report_markdown, generate_match_report_pdf

router = APIRouter(prefix="/matching", tags=["Matching"], dependencies=[Depends(require_candidate_user)])


@router.post("/compare")
def compare_jobs(
    payload: CompareJobsRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Compare one owned resume with two to five supplied job descriptions."""
    try:
        resume_oid = parse_object_id(payload.resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid resume_id.") from exc
    resume = db["resumes"].find_one({"_id": resume_oid, "user_id": current_user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    profile = db["user_profiles"].find_one({"user_id": current_user["id"]}) or {}
    settings = get_settings()
    weights = profile.get("scoring_weights") or settings.default_weights.as_percentages()
    comparisons = []
    for item in payload.jobs:
        try:
            job = analyze_job_description(item.job_description, item.job_title, item.company, item.location, item.experience_required)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"{item.job_title}: {exc}") from exc
        result = compute_detailed_match(
            resume_data=resume,
            job_data=job,
            weights=weights,
            enable_sentence_transformers=settings.enable_sentence_transformers,
            sentence_transformer_model=settings.sentence_transformer_model,
        )
        comparisons.append({
            "job_title": item.job_title,
            "company": item.company or "Not specified",
            "location": item.location or "Not specified",
            "overall_match_score": result["overall_match_score"],
            "alignment_band": result["alignment_band"],
            "matched_skills": result["matched_skills"],
            "missing_skills": result["missing_skills"],
            "semantic_similarity_score": result["semantic_similarity_score"],
            "experience_analysis": result["experience_analysis"],
            "education_analysis": result["education_analysis"],
            "weights_used": result["weights_used"],
            "explanation": "Weighted skill coverage, semantic text similarity, stated experience, and education alignment. This is decision support only.",
        })
    comparisons.sort(key=lambda row: row["overall_match_score"], reverse=True)
    for rank, comparison in enumerate(comparisons, 1):
        comparison["rank"] = rank
    return {"resume_id": payload.resume_id, "comparisons": comparisons, "total": len(comparisons), "decision_support_notice": "Use this comparison to prioritize further review, not as an automatic hiring decision."}


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
def run_match_analysis(
    payload: MatchAnalyzeRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    # 1. Load user's resume
    try:
        resume_oid = parse_object_id(payload.resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid resume_id.") from exc

    resume_doc = db["resumes"].find_one({"_id": resume_oid, "user_id": current_user["id"]})
    if not resume_doc:
        raise HTTPException(status_code=404, detail="Resume not found.")

    # 2. Load saved job OR analyze inline job description
    job_doc: dict[str, Any] | None = None
    if payload.job_id:
        try:
            job_oid = parse_object_id(payload.job_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid job_id.") from exc
        job_doc = db["jobs"].find_one({"_id": job_oid, "user_id": current_user["id"]})
        if not job_doc:
            raise HTTPException(status_code=404, detail="Job not found.")
        job_id_str = str(job_doc["_id"])
    elif payload.job_description:
        try:
            parsed_job = analyze_job_description(
                job_description=payload.job_description,
                job_title=payload.job_title or "Target Role",
                company=payload.company or "",
                location=payload.location or "",
                experience_required=payload.experience_required or "",
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        now = datetime.now(timezone.utc)
        job_doc = {"user_id": current_user["id"], **parsed_job, "created_at": now, "updated_at": now}
        res_job = db["jobs"].insert_one(job_doc)
        job_doc["_id"] = res_job.inserted_id
        job_id_str = str(res_job.inserted_id)
    else:
        raise HTTPException(
            status_code=400,
            detail="Provide either a saved job_id or a job_description to match against.",
        )

    # 3. Resolve weights (request override -> user profile -> env defaults)
    settings = get_settings()
    if payload.weights is not None:
        weights_dict = payload.weights.model_dump()
    else:
        profile = db["user_profiles"].find_one({"user_id": current_user["id"]})
        weights_dict = (
            profile.get("scoring_weights")
            if profile and profile.get("scoring_weights")
            else settings.default_weights.as_percentages()
        )

    match_result = compute_detailed_match(
        resume_data=resume_doc,
        job_data=job_doc,
        weights=weights_dict,
        enable_sentence_transformers=settings.enable_sentence_transformers,
        sentence_transformer_model=settings.sentence_transformer_model,
    )
    match_result["compatibility_explanation"] = generate_compatibility_explanation(
        match_result,
        job_title=job_doc.get("job_title", "Target Role"),
        llm_provider=settings.llm_provider,
        llm_api_key=settings.llm_api_key,
        llm_model=settings.llm_model,
    )

    now = datetime.now(timezone.utc)
    # Store IDs & metadata without duplicating full resume_text!
    analysis_doc = {
        "user_id": current_user["id"],
        "resume_id": str(resume_doc["_id"]),
        "resume_filename": resume_doc.get("filename", "Resume"),
        "candidate_name": resume_doc.get("candidate_name", "Not detected"),
        "job_id": job_id_str,
        "job_title": job_doc.get("job_title", "Untitled Role"),
        "company": job_doc.get("company", "Not specified"),
        "location": job_doc.get("location", "Not specified"),
        **match_result,
        "created_at": now,
        "updated_at": now,
    }
    res_analysis = db["analyses"].insert_one(analysis_doc)
    analysis_doc["_id"] = res_analysis.inserted_id

    return {
        "message": "Match analysis completed successfully.",
        "analysis": serialize_doc(analysis_doc),
    }


@router.get("/history")
def get_match_history(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    query = {"user_id": current_user["id"]}
    total = db["analyses"].count_documents(query)
    skip = (page - 1) * limit
    cursor = db["analyses"].find(query).sort("created_at", DESCENDING).skip(skip).limit(limit)
    return {
        "items": [serialize_doc(doc) for doc in cursor],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, (total + limit - 1) // limit),
    }


@router.get("/{analysis_id}")
def get_match_analysis(
    analysis_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    try:
        oid = parse_object_id(analysis_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    doc = db["analyses"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Match analysis not found.")
    return {"analysis": serialize_doc(doc)}


@router.get("/{analysis_id}/report")
def export_match_report(
    analysis_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> PlainTextResponse:
    try:
        oid = parse_object_id(analysis_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    doc = db["analyses"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Match analysis not found.")

    md = generate_match_report_markdown(
        analysis=doc,
        resume_name=doc.get("resume_filename", "Resume"),
        job_title=doc.get("job_title", "Target Role"),
        company=doc.get("company", ""),
    )
    return PlainTextResponse(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="hirematch-report-{analysis_id}.md"'
        },
    )


@router.get("/{analysis_id}/report.pdf")
def export_match_report_pdf(
    analysis_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Response:
    try:
        oid = parse_object_id(analysis_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid analysis_id.") from exc
    doc = db["analyses"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Match analysis not found.")
    markdown = generate_match_report_markdown(
        analysis=doc,
        resume_name=doc.get("resume_filename", "Resume"),
        job_title=doc.get("job_title", "Target Role"),
        company=doc.get("company", ""),
    )
    return Response(
        content=generate_match_report_pdf(markdown),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="hirematch-report-{analysis_id}.pdf"'},
    )


@router.delete("/{analysis_id}")
def delete_match_analysis(
    analysis_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, str]:
    try:
        oid = parse_object_id(analysis_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    res = db["analyses"].delete_one({"_id": oid, "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Match analysis not found.")
    return {"message": "Match analysis deleted successfully."}
