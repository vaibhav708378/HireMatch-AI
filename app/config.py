"""Centralized environment-based configuration for HireMatch-AI."""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH, override=False)

logger = logging.getLogger("hirematch.config")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_float(value: str | None, default: float) -> float:
    if value is None or not value.strip():
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _parse_origins(value: str | None) -> List[str]:
    if not value or not value.strip():
        return ["http://localhost:5173", "http://127.0.0.1:5173"]
    return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]


@dataclass
class ScoringWeights:
    """Configurable match score weights (normalized automatically to sum to 1.0)."""

    skills: float = 40.0
    semantic: float = 30.0
    experience: float = 20.0
    education: float = 10.0

    def normalized(self) -> dict[str, float]:
        values = {
            "skills": max(0.0, float(self.skills)),
            "semantic": max(0.0, float(self.semantic)),
            "experience": max(0.0, float(self.experience)),
            "education": max(0.0, float(self.education)),
        }
        total = sum(values.values())
        if total <= 0:
            return {"skills": 0.4, "semantic": 0.3, "experience": 0.2, "education": 0.1}
        return {k: round(v / total, 4) for k, v in values.items()}

    def as_percentages(self) -> dict[str, float]:
        norm = self.normalized()
        return {k: round(v * 100.0, 2) for k, v in norm.items()}


@dataclass
class Settings:
    app_name: str = "HireMatch-AI"
    app_env: str = "development"
    debug: bool = False

    mongodb_uri: str = "mongodb://localhost:27017/"
    database_name: str = "hirematch_ai"

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440

    cors_origins: List[str] = field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    upload_dir: Path = BASE_DIR / "uploads"
    max_upload_size_mb: int = 5
    api_rate_limit_per_minute: int = 120
    auth_rate_limit_per_minute: int = 12

    default_weights: ScoringWeights = field(default_factory=ScoringWeights)

    enable_sentence_transformers: bool = False
    sentence_transformer_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    enable_cross_encoder: bool = False
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    cross_encoder_top_k: int = 20
    cross_encoder_blend_weight: float = 0.30

    enable_ocr: bool = False
    ocr_language: str = "en"
    ocr_max_pages: int = 5

    enable_lightgbm_ranker: bool = False
    lightgbm_model_path: str = ""
    lightgbm_min_validated_rows: int = 200

    spacy_model: str = "en_core_web_sm"

    llm_provider: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 15.0

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True
    frontend_base_url: str = "http://localhost:5173"

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def email_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_from_email)

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_provider and self.llm_api_key)


def load_settings() -> Settings:
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    jwt_secret = os.getenv("JWT_SECRET_KEY", "").strip()

    if not jwt_secret:
        if app_env == "production":
            raise RuntimeError(
                "JWT_SECRET_KEY environment variable is required in production."
            )
        # Ephemeral dev secret prevents hardcoded weak secret in source code.
        jwt_secret = secrets.token_urlsafe(48)
        logger.warning(
            "JWT_SECRET_KEY not set in environment; generated an ephemeral key for this process. "
            "Set JWT_SECRET_KEY in .env so sessions persist across restarts."
        )

    upload_dir_raw = os.getenv("UPLOAD_DIR", "uploads").strip()
    upload_dir = Path(upload_dir_raw)
    if not upload_dir.is_absolute():
        upload_dir = (BASE_DIR / upload_dir).resolve()

    mongodb_uri = (
        os.getenv("MONGODB_URI")
        or os.getenv("MONGODB_URL")
        or "mongodb://localhost:27017/"
    ).strip()

    database_name = os.getenv("DATABASE_NAME", "hirematch_ai").strip() or "hirematch_ai"

    return Settings(
        app_name=os.getenv("APP_NAME", "HireMatch-AI").strip(),
        app_env=app_env,
        debug=_parse_bool(os.getenv("DEBUG"), False),
        mongodb_uri=mongodb_uri,
        database_name=database_name,
        jwt_secret_key=jwt_secret,
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256").strip() or "HS256",
        jwt_access_token_expire_minutes=_parse_int(
            os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES"), 1440
        ),
        cors_origins=_parse_origins(os.getenv("CORS_ORIGINS")),
        upload_dir=upload_dir,
        max_upload_size_mb=max(1, _parse_int(os.getenv("MAX_UPLOAD_SIZE_MB"), 5)),
        api_rate_limit_per_minute=max(30, _parse_int(os.getenv("API_RATE_LIMIT_PER_MINUTE"), 120)),
        auth_rate_limit_per_minute=max(5, _parse_int(os.getenv("AUTH_RATE_LIMIT_PER_MINUTE"), 12)),
        default_weights=ScoringWeights(
            skills=_parse_float(os.getenv("MATCH_WEIGHT_SKILLS"), 40.0),
            semantic=_parse_float(os.getenv("MATCH_WEIGHT_SEMANTIC"), 30.0),
            experience=_parse_float(os.getenv("MATCH_WEIGHT_EXPERIENCE"), 20.0),
            education=_parse_float(os.getenv("MATCH_WEIGHT_EDUCATION"), 10.0),
        ),
        enable_sentence_transformers=_parse_bool(
            os.getenv("ENABLE_SENTENCE_TRANSFORMERS"), False
        ),
        sentence_transformer_model=os.getenv(
            "SENTENCE_TRANSFORMER_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        ).strip(),
        enable_cross_encoder=_parse_bool(os.getenv("ENABLE_CROSS_ENCODER"), False),
        cross_encoder_model=os.getenv(
            "CROSS_ENCODER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"
        ).strip(),
        cross_encoder_top_k=max(1, min(100, _parse_int(os.getenv("CROSS_ENCODER_TOP_K"), 20))),
        cross_encoder_blend_weight=max(
            0.0, min(1.0, _parse_float(os.getenv("CROSS_ENCODER_BLEND_WEIGHT"), 0.30))
        ),
        enable_ocr=_parse_bool(os.getenv("ENABLE_OCR"), False),
        ocr_language=os.getenv("OCR_LANGUAGE", "en").strip() or "en",
        ocr_max_pages=max(1, min(20, _parse_int(os.getenv("OCR_MAX_PAGES"), 5))),
        enable_lightgbm_ranker=_parse_bool(os.getenv("ENABLE_LIGHTGBM_RANKER"), False),
        lightgbm_model_path=os.getenv("LIGHTGBM_MODEL_PATH", "").strip(),
        lightgbm_min_validated_rows=max(1, _parse_int(os.getenv("LIGHTGBM_MIN_VALIDATED_ROWS"), 200)),
        spacy_model=os.getenv("SPACY_MODEL", "en_core_web_sm").strip() or "en_core_web_sm",
        llm_provider=os.getenv("LLM_PROVIDER", "").strip().lower(),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        llm_model=os.getenv("LLM_MODEL", "").strip(),
        llm_timeout_seconds=max(1.0, min(60.0, _parse_float(os.getenv("LLM_TIMEOUT_SECONDS"), 15.0))),
        smtp_host=os.getenv("SMTP_HOST", "").strip(),
        smtp_port=_parse_int(os.getenv("SMTP_PORT"), 587),
        smtp_username=os.getenv("SMTP_USERNAME", "").strip(),
        smtp_password=os.getenv("SMTP_PASSWORD", "").strip(),
        smtp_from_email=os.getenv("SMTP_FROM_EMAIL", "").strip(),
        smtp_use_tls=_parse_bool(os.getenv("SMTP_USE_TLS"), True),
        frontend_base_url=os.getenv(
            "FRONTEND_BASE_URL", "http://localhost:5173"
        ).strip().rstrip("/"),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()
