"""Backwards-compatible database helpers delegating to app.database.

Preserves existing function signatures (`test_connection`, `insert_candidate`,
`get_candidates`, `insert_job`, `save_match_result`) without crashing at import
time when MongoDB is unreachable.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.database import db_manager, get_collection


def __getattr__(name: str) -> Any:
    """Lazily resolve legacy module-level attributes for backwards compatibility."""
    if name == "client":
        return db_manager.get_client()
    if name == "db":
        return db_manager.get_db()
    if name == "DATABASE_NAME":
        return db_manager.get_db().name
    if name == "candidates_collection":
        return get_collection("candidates")
    if name == "jobs_collection":
        return get_collection("jobs")
    if name == "match_results_collection":
        return get_collection("match_results")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def test_connection() -> bool:
    try:
        ok = db_manager.ping()
        if ok:
            print("MongoDB connected successfully!")
            print("Database:", db_manager.get_db().name)
        else:
            print("MongoDB connection failed.")
        return ok
    except Exception as error:
        print("MongoDB connection failed:", error)
        return False


def insert_candidate(candidate: dict[str, Any]):
    doc = dict(candidate)
    doc["created_at"] = datetime.now(timezone.utc)
    return get_collection("candidates").insert_one(doc)


def get_candidates() -> list[dict[str, Any]]:
    return list(get_collection("candidates").find({}, {"resume_text": 0}))


def insert_job(job: dict[str, Any]):
    doc = dict(job)
    doc["created_at"] = datetime.now(timezone.utc)
    return get_collection("jobs").insert_one(doc)


def save_match_result(result: dict[str, Any]):
    doc = dict(result)
    doc["created_at"] = datetime.now(timezone.utc)
    return get_collection("match_results").insert_one(doc)


if __name__ == "__main__":
    test_connection()
    db_manager.close()
