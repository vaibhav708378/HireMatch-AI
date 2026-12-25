"""Gated LightGBM ranking adapter; no training or fabricated examples occur here."""

from __future__ import annotations

import importlib.util
import json
import logging
import math
from pathlib import Path
from threading import Lock
from typing import Any

logger = logging.getLogger("hirematch.learning_to_rank")
FEATURE_NAMES = ["skills", "semantic", "experience", "education"]

_booster: Any = None
_loaded_path: str | None = None
_load_attempted = False
_load_failed = False
_lock = Lock()


def _metadata_for(model_path: str) -> dict[str, Any] | None:
    if not model_path:
        return None
    metadata_path = Path(f"{model_path}.metadata.json")
    try:
        with metadata_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _validate_metadata(metadata: dict[str, Any] | None, minimum_rows: int) -> bool:
    return bool(
        metadata
        and metadata.get("validation_passed") is True
        and metadata.get("data_reviewed") is True
        and metadata.get("uses_protected_attributes") is False
        and metadata.get("feature_names") == FEATURE_NAMES
        and isinstance(metadata.get("model_version"), str)
        and bool(metadata["model_version"].strip())
        and isinstance(metadata.get("validated_training_rows"), int)
        and metadata["validated_training_rows"] >= minimum_rows
    )


def _get_booster(model_path: str, minimum_rows: int) -> Any:
    global _booster, _loaded_path, _load_attempted, _load_failed
    if _load_attempted and _loaded_path == model_path:
        return _booster
    with _lock:
        if _load_attempted and _loaded_path == model_path:
            return _booster
        _load_attempted = True
        _loaded_path = model_path
        _booster = None
        try:
            path = Path(model_path)
            if not path.is_file() or not _validate_metadata(_metadata_for(model_path), minimum_rows):
                raise ValueError("Model artifact is missing validated training metadata")
            import lightgbm as lgb  # type: ignore[import-not-found]

            booster = lgb.Booster(model_file=str(path))
            if list(booster.feature_name()) != FEATURE_NAMES:
                raise ValueError("Unexpected LightGBM feature schema")
            _booster = booster
            _load_failed = False
            logger.info("Loaded validated LightGBM ranker.")
        except Exception as exc:
            _load_failed = True
            logger.warning("LightGBM ranker unavailable (%s); using explainable match ranking.", type(exc).__name__)
    return _booster


def get_ranker_status(configured: bool, model_path: str, minimum_rows: int = 200) -> dict[str, Any]:
    installed = importlib.util.find_spec("lightgbm") is not None
    loaded = _booster is not None and _loaded_path == model_path
    metadata = _metadata_for(model_path)
    metadata_valid = _validate_metadata(metadata, minimum_rows)
    if not configured:
        state = "disabled"
    elif loaded:
        state = "ready"
    elif not model_path:
        state = "model_path_missing"
    elif _load_failed and _loaded_path == model_path:
        state = "model_load_failed"
    elif not metadata_valid:
        state = "validated_metadata_missing_or_insufficient"
    elif not installed:
        state = "dependency_missing"
    else:
        state = "configured_not_loaded"
    return {
        "configured": configured,
        "package_installed": installed,
        "model_loaded": loaded,
        "status": state,
        "model_version": metadata.get("model_version") if metadata_valid and metadata else None,
    }


def apply_learning_to_ranker(
    candidates: list[dict[str, Any]],
    *,
    enabled: bool,
    model_path: str,
    minimum_validated_rows: int = 200,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Attach cohort-normalized rank scores when a validated artifact is usable."""
    rows = [dict(row) for row in candidates]
    if not enabled:
        return rows, {"applied": False, "status": "disabled"}
    if not rows:
        return rows, {"applied": False, "status": "no_candidates"}
    model = _get_booster(model_path, minimum_validated_rows)
    if model is None:
        status = "model_load_failed" if _load_failed else "validated_model_unavailable"
        return rows, {"applied": False, "status": status}

    matrix = [
        [
            float(row.get("skill_alignment_score", 0.0) or 0.0),
            float(row.get("semantic_similarity_score", 0.0) or 0.0),
            float(row.get("experience_alignment_score", 0.0) or 0.0),
            float(row.get("education_alignment_score", 0.0) or 0.0),
        ]
        for row in rows
    ]
    try:
        values = [float(value) for value in model.predict(matrix)]
        if len(values) != len(rows) or any(not math.isfinite(value) for value in values):
            raise ValueError("LightGBM returned invalid scores")
    except Exception as exc:
        logger.warning("LightGBM inference failed (%s); using explainable match ranking.", type(exc).__name__)
        return rows, {"applied": False, "status": "inference_failed"}

    low, high = min(values), max(values)
    for row, raw_score in zip(rows, values):
        normalized = 50.0 if high == low else ((raw_score - low) / (high - low)) * 100.0
        row["learning_to_rank_score"] = round(normalized, 2)
        row["ranking_score"] = row["learning_to_rank_score"]
        row["ranking_method"] = "validated_lightgbm_ranker"
        row["ranking_explanation"] = (
            "Ranked using validated training data and skills, semantic similarity, experience, and education. "
            "The cohort-normalized rank score is not a hiring probability; human review is required."
        )
    return rows, {
        "applied": True,
        "status": "ready",
        "model_version": (_metadata_for(model_path) or {}).get("model_version"),
        "reranked_count": len(rows),
        "score_label": "cohort-normalized learning-to-rank index (0–100; not a probability)",
    }
