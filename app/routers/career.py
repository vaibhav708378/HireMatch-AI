"""Candidate cover letter and interview preparation APIs."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pymongo import DESCENDING
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import CoverLetterRequest, InterviewAnswerRequest, InterviewGenerateRequest
from app.security import get_current_user, require_role
from src.career_assistant import evaluate_interview_answer, generate_cover_letter, generate_interview_questions, get_interview_generation_mode

router = APIRouter(prefix="/career", tags=["Career AI"])


@router.post("/cover-letter")
def cover_letter(payload: CoverLetterRequest, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "candidate")
    try:
        resume_oid = parse_object_id(payload.resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid resume_id.") from exc
    resume = db["resumes"].find_one({"_id": resume_oid, "user_id": current_user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    job = None
    if payload.job_id:
        try:
            job_oid = parse_object_id(payload.job_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid job_id.") from exc
        job = db["recruiter_jobs"].find_one({"_id": job_oid, "status": "published"}) or db["jobs"].find_one({"_id": job_oid, "user_id": current_user["id"]})
        if not job:
            raise HTTPException(status_code=404, detail="Job not found.")
    description = payload.job_description or (job or {}).get("job_description", "")
    title = payload.job_title or (job or {}).get("job_title", "Target Role")
    company = payload.company or (job or {}).get("company", "")
    if len(description.strip()) < 20:
        raise HTTPException(status_code=422, detail="Provide a job description or choose an analyzed job.")
    settings = get_settings()
    result = generate_cover_letter(resume, title, company, description, settings.llm_provider, settings.llm_api_key, settings.llm_model)
    return {"resume_id": payload.resume_id, "job_title": title, "company": company, **result}


@router.post("/interviews")
def create_interview(payload: InterviewGenerateRequest, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "candidate")
    resume = None
    if payload.resume_id:
        try:
            resume_oid = parse_object_id(payload.resume_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid resume_id.") from exc
        resume = db["resumes"].find_one({"_id": resume_oid, "user_id": current_user["id"]})
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found.")
    settings = get_settings()
    questions = generate_interview_questions(payload.role, payload.difficulty, payload.interview_type, resume, payload.job_description or "", settings.llm_provider, settings.llm_api_key, settings.llm_model)
    now = datetime.now(timezone.utc)
    doc = {"user_id": current_user["id"], "role": payload.role, "difficulty": payload.difficulty, "interview_type": payload.interview_type, "resume_id": payload.resume_id, "questions": questions, "answers": [], "created_at": now, "updated_at": now}
    result = db["interview_sessions"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return {"session": serialize_doc(doc), "generation_mode": get_interview_generation_mode(settings.llm_provider, settings.llm_api_key), "notice": "Suggested answers are coaching guidance. Validate them against your own experience."}


@router.post("/interviews/{session_id}/answer")
def answer_interview_question(session_id: str, payload: InterviewAnswerRequest, current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "candidate")
    try:
        oid = parse_object_id(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid interview session.") from exc
    session = db["interview_sessions"].find_one({"_id": oid, "user_id": current_user["id"]})
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    question = next((q for q in session.get("questions", []) if q.get("id") == payload.question_id), None)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found in this session.")
    settings = get_settings()
    feedback = evaluate_interview_answer(
        payload.answer,
        question,
        llm_provider=settings.llm_provider,
        llm_api_key=settings.llm_api_key,
        llm_model=settings.llm_model,
    )
    entry = {"question_id": payload.question_id, "answer": payload.answer.strip(), "feedback": feedback, "created_at": datetime.now(timezone.utc).isoformat()}
    db["interview_sessions"].update_one({"_id": oid, "user_id": current_user["id"]}, {"$push": {"answers": entry}, "$set": {"updated_at": datetime.now(timezone.utc)}})
    return {"feedback": feedback}


@router.get("/interviews")
def list_interviews(current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "candidate")
    sessions = list(db["interview_sessions"].find({"user_id": current_user["id"]}).sort("created_at", DESCENDING).limit(30))
    return {"items": [serialize_doc(item) for item in sessions]}


@router.get("/interviews/analytics")
def interview_analytics(current_user: dict[str, Any] = Depends(get_current_user), db: Database = Depends(get_db)) -> dict[str, Any]:
    require_role(current_user, "candidate")
    sessions = list(db["interview_sessions"].find({"user_id": current_user["id"]}, {"role": 1, "created_at": 1, "questions": 1, "answers": 1}).sort("created_at", DESCENDING).limit(100))
    score_rows = []
    category_totals: dict[str, list[float]] = {}
    for session in sessions:
        categories = {question.get("id"): question.get("category", "other") for question in session.get("questions", [])}
        for answer in session.get("answers", []):
            score = (answer.get("feedback") or {}).get("score")
            if isinstance(score, (int, float)):
                score_rows.append({"role": session.get("role", "Interview"), "score": float(score), "date": answer.get("created_at")})
                category = categories.get(answer.get("question_id"), "other")
                category_totals.setdefault(category, []).append(float(score))
    recent = sorted(score_rows, key=lambda row: row.get("date") or "", reverse=True)[:20]
    return {
        "sessions_created": len(sessions),
        "answers_reviewed": len(score_rows),
        "average_practice_score": round(sum(row["score"] for row in score_rows) / len(score_rows), 1) if score_rows else None,
        "category_averages": [{"category": category, "average_score": round(sum(scores) / len(scores), 1), "answers": len(scores)} for category, scores in sorted(category_totals.items())],
        "score_history": recent,
        "notice": "Practice feedback measures rubric coverage and answer structure. It is not a prediction of interview or hiring outcomes.",
    }
