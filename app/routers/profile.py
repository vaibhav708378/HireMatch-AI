"""User profile and configurable scoring/settings routes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import ProfileUpdateRequest
from app.security import get_current_user, require_candidate_user
from src.job_matcher import get_sentence_transformer_status
from src.reranking_service import get_reranker_status
from src.ocr_service import get_ocr_status
from src.learning_to_rank_service import get_ranker_status
from src.text_preprocessing import get_nlp_status

router = APIRouter(prefix="/profile", tags=["Profile & Settings"], dependencies=[Depends(require_candidate_user)])


def _ensure_profile(user: dict[str, Any], db: Database) -> dict[str, Any]:
    existing = db["user_profiles"].find_one({"user_id": user["id"]})
    if existing:
        return existing
    now = datetime.now(timezone.utc)
    settings = get_settings()
    doc = {
        "user_id": user["id"],
        "full_name": user.get("full_name", ""),
        "email": user.get("email", ""),
        "headline": "",
        "location": "",
        "phone": "",
        "linkedin_url": "",
        "github_url": "",
        "target_role": "",
        "bio": "",
        "scoring_weights": settings.default_weights.as_percentages(),
        "email_notifications": False,
        "compact_tables": False,
        "created_at": now,
        "updated_at": now,
    }
    db["user_profiles"].insert_one(doc)
    return doc


@router.get("")
def get_profile(
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    profile = _ensure_profile(current_user, db)
    settings = get_settings()
    embedding_info = get_sentence_transformer_status(
        settings.enable_sentence_transformers,
        settings.sentence_transformer_model,
    )
    reranker_info = get_reranker_status(settings.enable_cross_encoder, settings.cross_encoder_model)
    ocr_info = get_ocr_status(settings.enable_ocr, settings.ocr_language)
    ranker_info = get_ranker_status(settings.enable_lightgbm_ranker, settings.lightgbm_model_path, settings.lightgbm_min_validated_rows)
    nlp_info = get_nlp_status()
    return {
        "profile": serialize_doc(profile),
        "server_capabilities": {
            "email_reset_configured": settings.email_configured,
            "llm_configured": settings.llm_configured,
            "llm_provider": settings.llm_provider or None,
            "sentence_transformers_enabled": embedding_info["configured"] and embedding_info["package_installed"],
            "sentence_transformers_status": embedding_info["status"],
            "sentence_transformer_model_loaded": embedding_info["model_loaded"],
            "spacy_status": nlp_info["status"],
            "cross_encoder_enabled": reranker_info["configured"],
            "cross_encoder_status": reranker_info["status"],
            "ocr_enabled": ocr_info["configured"],
            "ocr_status": ocr_info["status"],
            "lightgbm_ranker_enabled": ranker_info["configured"],
            "lightgbm_ranker_status": ranker_info["status"],
            "max_upload_size_mb": settings.max_upload_size_mb,
        },
    }


@router.put("")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    _ensure_profile(current_user, db)
    now = datetime.now(timezone.utc)
    updates: dict[str, Any] = {"updated_at": now}

    for field in (
        "full_name",
        "headline",
        "location",
        "phone",
        "linkedin_url",
        "github_url",
        "target_role",
        "bio",
        "email_notifications",
        "compact_tables",
    ):
        val = getattr(payload, field)
        if val is not None:
            updates[field] = val.strip() if isinstance(val, str) else val

    if payload.scoring_weights is not None:
        w = payload.scoring_weights.model_dump()
        total = sum(w.values())
        if total <= 0:
            raise HTTPException(
                status_code=400,
                detail="Scoring weights must sum to a value greater than 0.",
            )
        # Normalize to percentages summing to 100
        updates["scoring_weights"] = {k: round((v / total) * 100.0, 2) for k, v in w.items()}

    db["user_profiles"].update_one({"user_id": current_user["id"]}, {"$set": updates})

    if payload.full_name is not None:
        try:
            user_oid = parse_object_id(current_user["id"])
            db["users"].update_one(
                {"_id": user_oid},
                {"$set": {"full_name": updates["full_name"], "updated_at": now}},
            )
        except ValueError:
            pass

    updated = db["user_profiles"].find_one({"user_id": current_user["id"]})
    return {"message": "Profile updated successfully.", "profile": serialize_doc(updated)}
