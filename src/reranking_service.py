"""Optional Cross-Encoder reranking for the shortlist from the existing matcher."""

from __future__ import annotations

import importlib.util
import logging
import math
from threading import Lock
from typing import Any

logger = logging.getLogger("hirematch.reranker")

_model: Any = None
_model_name: str | None = None
_load_attempted = False
_load_failed = False
_lock = Lock()


def _get_model(model_name: str) -> Any:
    global _model, _model_name, _load_attempted, _load_failed
    if _load_attempted and _model_name == model_name:
        return _model
    with _lock:
        if _load_attempted and _model_name == model_name:
            return _model
        _load_attempted = True
        _model_name = model_name
        try:
            from sentence_transformers import CrossEncoder  # type: ignore[import-not-found]

            _model = CrossEncoder(model_name, device="cpu")
            _load_failed = False
            logger.info("Loaded Cross-Encoder model '%s' on CPU.", model_name)
        except Exception as exc:
            _model = None
            _load_failed = True
            logger.warning("Cross-Encoder unavailable (%s); using existing match ranking.", type(exc).__name__)
    return _model


def get_reranker_status(configured: bool, model_name: str) -> dict[str, Any]:
    installed = importlib.util.find_spec("sentence_transformers") is not None
    loaded = _model is not None and _model_name == model_name
    if not configured:
        state = "disabled"
    elif loaded:
        state = "ready"
    elif _load_failed and _model_name == model_name:
        state = "model_load_failed"
    elif not installed:
        state = "dependency_missing"
    else:
        state = "configured_not_loaded"
    return {"configured": configured, "package_installed": installed, "model_loaded": loaded, "status": state, "model": model_name}


def _normalized_relevance(logit: float) -> float:
    """Map an uncalibrated relevance logit into a labelled 0–100 index."""
    if logit >= 0:
        value = 1.0 / (1.0 + math.exp(-min(logit, 60.0)))
    else:
        exp_value = math.exp(max(logit, -60.0))
        value = exp_value / (1.0 + exp_value)
    return round(value * 100.0, 2)


def rerank_top_candidates(
    job_description: str,
    candidates: list[dict[str, Any]],
    *,
    enabled: bool,
    model_name: str,
    top_k: int = 20,
    blend_weight: float = 0.30,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Rerank only the existing matcher's top candidates, with safe fallback."""
    rows = [dict(row) for row in candidates]
    for row in rows:
        base = float(row.get("match_score", row.get("overall_match_score", 0.0)) or 0.0)
        row["base_match_score"] = round(max(0.0, min(100.0, base)), 2)
        row["ranking_score"] = row["base_match_score"]
        row["ranking_method"] = "explainable_matcher"
        row["cross_encoder_relevance_index"] = None
    if not enabled or not rows:
        return rows, {"applied": False, "status": "disabled" if not enabled else "no_candidates", "reranked_count": 0}

    shortlist_size = max(1, min(int(top_k), 100))
    shortlist = sorted(rows, key=lambda item: item["base_match_score"], reverse=True)[:shortlist_size]
    model = _get_model(model_name)
    if model is None:
        status = "model_load_failed" if _load_failed else "dependency_missing"
        return rows, {"applied": False, "status": status, "reranked_count": 0}

    pairs = [
        [job_description[:12_000], str(row.get("resume_text") or "")[:12_000]]
        for row in shortlist
    ]
    try:
        raw_scores = model.predict(pairs, show_progress_bar=False)
        values = [float(value) for value in raw_scores]
        if len(values) != len(shortlist) or any(not math.isfinite(value) for value in values):
            raise ValueError("Cross-Encoder returned invalid scores")
    except Exception as exc:
        logger.warning("Cross-Encoder inference failed (%s); using existing match ranking.", type(exc).__name__)
        return rows, {"applied": False, "status": "inference_failed", "reranked_count": 0}

    weight = max(0.0, min(1.0, float(blend_weight)))
    for row, logit in zip(shortlist, values):
        relevance = _normalized_relevance(logit)
        row["cross_encoder_relevance_index"] = relevance
        row["ranking_score"] = round((1.0 - weight) * row["base_match_score"] + weight * relevance, 2)
        row["ranking_method"] = "explainable_matcher+cross_encoder"
        row["ranking_explanation"] = (
            "Combined the existing explainable compatibility score with a normalized Cross-Encoder relevance index. "
            "The relevance index is uncalibrated and is not a hiring probability."
        )
    return rows, {
        "applied": True,
        "status": "ready",
        "model": model_name,
        "reranked_count": len(shortlist),
        "top_k": shortlist_size,
        "blend_weight": weight,
        "score_label": "combined compatibility score (0–100; not a hiring probability)",
        "relevance_label": "normalized Cross-Encoder relevance index (0–100; uncalibrated)",
    }
