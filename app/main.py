"""Main FastAPI entrypoint for HireMatch-AI."""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError

from app.config import get_settings
from app.database import DatabaseUnavailableError, db_manager
from app.routers import (
    applications,
    auth,
    dashboard,
    improvement,
    jobs,
    matching,
    profile,
    recruiter,
    marketplace,
    career,
    resumes,
    skills,
)
from src.text_preprocessing import get_nlp_status
from src.job_matcher import get_sentence_transformer_status
from src.reranking_service import get_reranker_status
from src.ocr_service import get_ocr_status
from src.learning_to_rank_service import get_ranker_status
from src.llm_service import provider_status

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("hirematch.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Starting %s (%s mode)", settings.app_name, settings.app_env)
    try:
        db_manager.connect()
        if db_manager.ping():
            db_manager.ensure_indexes()
        else:
            logger.warning("MongoDB ping failed at startup; API will return 503 on DB operations until reachable.")
    except Exception as exc:
        logger.warning("Startup DB initialization warning: %s", type(exc).__name__)
    yield
    db_manager.close()
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title="HireMatch-AI API",
        description=(
            "AI-powered Resume Screening, Skill Extraction, Job Description Analysis, "
            "Explainable Resume-Job Matching, Skill Gap Analysis, Resume Improvement, "
            "and Application Tracking API."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    # Per-process sliding-window limits. Multi-worker deployments should also
    # apply a shared gateway limiter so all workers use the same request budget.
    request_windows: dict[str, deque[float]] = defaultdict(deque)

    @application.middleware("http")
    async def rate_limit_requests(request: Request, call_next):
        if request.method == "OPTIONS" or request.url.path in {"/", "/health", "/docs", "/openapi.json", "/redoc"}:
            return await call_next(request)
        client_host = request.client.host if request.client else "unknown"
        now = time.monotonic()
        is_auth = request.url.path.startswith(("/auth/login", "/auth/register", "/auth/forgot-password", "/auth/reset-password"))
        limit = settings.auth_rate_limit_per_minute if is_auth else settings.api_rate_limit_per_minute
        window_key = f"{client_host}:{request.url.path}" if is_auth else f"{client_host}:api"
        window = request_windows[window_key]
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= limit:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Too many requests. Please wait and try again."},
                headers={"Retry-After": "60"},
            )
        window.append(now)
        if len(request_windows) > 5000:
            expired_before = now - 60
            for host in list(request_windows):
                if not request_windows[host] or request_windows[host][-1] < expired_before:
                    request_windows.pop(host, None)
        return await call_next(request)

    # Consistent error handlers (never leak stack traces or secrets)
    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = []
        for err in exc.errors():
            loc = ".".join(str(x) for x in err.get("loc", []) if x != "body")
            msg = err.get("msg", "Invalid input")
            errors.append(f"{loc}: {msg}" if loc else msg)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": errors[0] if errors else "Validation failed.", "errors": errors},
        )

    @application.exception_handler(DatabaseUnavailableError)
    async def db_unavailable_handler(request: Request, exc: DatabaseUnavailableError):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Database service is temporarily unavailable. Please try again."},
        )

    @application.exception_handler(ServerSelectionTimeoutError)
    async def db_timeout_handler(request: Request, exc: ServerSelectionTimeoutError):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Unable to connect to MongoDB. Ensure MongoDB is running and MONGODB_URI is correct."},
        )

    @application.exception_handler(PyMongoError)
    async def mongo_error_handler(request: Request, exc: PyMongoError):
        logger.error("MongoDB operation error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "A database error occurred while processing your request."},
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error("Unhandled API error on %s: %s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An unexpected server error occurred."},
        )

    @application.get("/", tags=["Health"])
    def root() -> dict[str, Any]:
        return {
            "name": settings.app_name,
            "version": "1.0.0",
            "docs_url": "/docs",
            "health_url": "/health",
        }

    @application.get("/health", tags=["Health"])
    def health() -> dict[str, Any]:
        db_ok = db_manager.ping()
        nlp_info = get_nlp_status()
        embedding_info = get_sentence_transformer_status(
            settings.enable_sentence_transformers,
            settings.sentence_transformer_model,
        )
        reranker_info = get_reranker_status(
            settings.enable_cross_encoder,
            settings.cross_encoder_model,
        )
        ocr_info = get_ocr_status(settings.enable_ocr, settings.ocr_language)
        ranker_info = get_ranker_status(
            settings.enable_lightgbm_ranker,
            settings.lightgbm_model_path,
            settings.lightgbm_min_validated_rows,
        )
        llm_info = provider_status(
            settings.llm_provider,
            settings.llm_configured,
            settings.llm_model,
        )
        return {
            "status": "healthy" if db_ok else "degraded",
            "backend_status": "healthy",
            "database_connected": db_ok,
            "mongodb": {"connected": db_ok, "status": "ready" if db_ok else "unavailable"},
            "database_name": settings.database_name,
            "nlp": nlp_info,
            "features": {
                "sentence_transformers": embedding_info,
                "cross_encoder": reranker_info,
                "llm": llm_info,
                "llm_configured": settings.llm_configured,
                "ocr": ocr_info,
                "lightgbm_ranker": ranker_info,
                "email_reset_configured": settings.email_configured,
            },
        }

    # Register REST API routers
    application.include_router(auth.router)
    application.include_router(resumes.router)
    application.include_router(jobs.router)
    application.include_router(matching.router)
    application.include_router(skills.router)
    application.include_router(improvement.router)
    application.include_router(applications.router)
    application.include_router(dashboard.router)
    application.include_router(profile.router)
    application.include_router(recruiter.router)
    application.include_router(marketplace.router)
    application.include_router(career.router)

    return application


app = create_app()
