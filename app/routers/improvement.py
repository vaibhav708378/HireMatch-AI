"""Resume improvement assistant and factual professional summary routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db, parse_object_id
from app.schemas.models import ResumeImproveRequest, SummaryGenerateRequest
from app.security import get_current_user, require_candidate_user
from src.resume_improver import (
    analyze_resume_improvements,
    generate_professional_summaries,
)

router = APIRouter(prefix="/resume", tags=["Resume Improvement"], dependencies=[Depends(require_candidate_user)])


def _load_resume_and_job(
    user_id: str,
    resume_id: str,
    job_id: str | None,
    db: Database,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    try:
        res_oid = parse_object_id(resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid resume_id.") from exc

    resume_doc = db["resumes"].find_one({"_id": res_oid, "user_id": user_id})
    if not resume_doc:
        raise HTTPException(status_code=404, detail="Resume not found.")

    job_doc = None
    if job_id:
        try:
            job_oid = parse_object_id(job_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid job_id.") from exc
        job_doc = db["jobs"].find_one({"_id": job_oid, "user_id": user_id})
        if not job_doc:
            raise HTTPException(status_code=404, detail="Job not found.")

    return resume_doc, job_doc


@router.post("/improve")
def improve_resume(
    payload: ResumeImproveRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    resume_doc, job_doc = _load_resume_and_job(
        current_user["id"], payload.resume_id, payload.job_id, db
    )
    report = analyze_resume_improvements(resume_data=resume_doc, job_data=job_doc)
    return {
        "resume_id": payload.resume_id,
        "resume_filename": resume_doc.get("filename"),
        "job_title": job_doc.get("job_title") if job_doc else None,
        "improvement": report,
    }


@router.post("/generate-summary")
def generate_summary(
    payload: SummaryGenerateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    resume_doc, job_doc = _load_resume_and_job(
        current_user["id"], payload.resume_id, payload.job_id, db
    )
    settings = get_settings()
    result = generate_professional_summaries(
        resume_data=resume_doc,
        job_data=job_doc,
        summary_type=payload.summary_type,
        llm_provider=settings.llm_provider,
        llm_api_key=settings.llm_api_key,
        llm_model=settings.llm_model,
    )
    return {
        "resume_id": payload.resume_id,
        "resume_filename": resume_doc.get("filename"),
        "job_title": job_doc.get("job_title") if job_doc else None,
        "result": result,
    }
