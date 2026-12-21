"""MongoDB connection management, schema validation, and index setup."""

from __future__ import annotations

import logging
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import get_settings

logger = logging.getLogger("hirematch.database")


class DatabaseUnavailableError(RuntimeError):
    """Raised when MongoDB cannot be reached or configured."""


class DatabaseManager:
    """Lazy MongoDB manager that avoids crashing at module import time."""

    def __init__(self) -> None:
        self._client: MongoClient | None = None
        self._db: Database | None = None
        self._indexes_initialized = False

    def connect(self, uri: str | None = None, db_name: str | None = None) -> Database:
        settings = get_settings()
        target_uri = uri or settings.mongodb_uri
        target_db = db_name or settings.database_name

        if self._client is None:
            try:
                self._client = MongoClient(
                    target_uri,
                    serverSelectionTimeoutMS=5000,
                    connectTimeoutMS=5000,
                    socketTimeoutMS=10000,
                )
            except Exception as exc:
                logger.error("Failed to initialize MongoDB client: %s", type(exc).__name__)
                raise DatabaseUnavailableError(
                    "Unable to initialize database connection. Verify MONGODB_URI configuration."
                ) from exc

        self._db = self._client[target_db]
        return self._db

    def get_client(self) -> MongoClient:
        if self._client is None:
            self.connect()
        assert self._client is not None
        return self._client

    def get_db(self) -> Database:
        if self._db is None:
            self.connect()
        assert self._db is not None
        return self._db

    def ping(self) -> bool:
        try:
            self.get_client().admin.command("ping")
            return True
        except Exception as exc:
            logger.warning("MongoDB ping failed: %s", type(exc).__name__)
            return False

    def ensure_indexes(self) -> None:
        """Create required indexes and JSON schema validators safely."""
        if self._indexes_initialized:
            return

        db = self.get_db()
        try:
            # Apply lightweight non-breaking schema validators where absent.
            self._apply_validators(db)

            # users
            db["users"].create_index([("email", ASCENDING)], unique=True, name="uniq_user_email")

            # user_profiles
            db["user_profiles"].create_index(
                [("user_id", ASCENDING)], unique=True, name="uniq_profile_user_id"
            )

            # resumes
            db["resumes"].create_index(
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_resumes_user_created",
            )
            db["resumes"].create_index(
                [("user_id", ASCENDING), ("file_hash", ASCENDING)],
                name="idx_resumes_user_hash",
            )

            # jobs
            db["jobs"].create_index(
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_jobs_user_created",
            )
            db["jobs"].create_index(
                [("user_id", ASCENDING), ("company", ASCENDING)],
                name="idx_jobs_user_company",
            )

            # analyses
            db["analyses"].create_index(
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_analyses_user_created",
            )
            db["analyses"].create_index(
                [("user_id", ASCENDING), ("resume_id", ASCENDING), ("job_id", ASCENDING)],
                name="idx_analyses_user_resume_job",
            )

            # applications
            db["applications"].create_index(
                [("user_id", ASCENDING), ("status", ASCENDING), ("updated_at", DESCENDING)],
                name="idx_apps_user_status_updated",
            )
            db["applications"].create_index(
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_apps_user_created",
            )

            # recruiter marketplace and candidate saved jobs
            db["recruiter_jobs"].create_index(
                [("recruiter_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_recruiter_jobs_owner_created",
            )
            db["recruiter_jobs"].create_index(
                [("status", ASCENDING), ("created_at", DESCENDING)],
                name="idx_recruiter_jobs_status_created",
            )
            db["applications"].create_index(
                [("recruiter_job_id", ASCENDING), ("user_id", ASCENDING)],
                unique=True,
                partialFilterExpression={"recruiter_job_id": {"$type": "string"}},
                name="uniq_candidate_application_per_posted_job",
            )
            db["saved_jobs"].create_index(
                [("user_id", ASCENDING), ("job_id", ASCENDING)],
                unique=True,
                name="uniq_saved_job_per_candidate",
            )
            db["recruiter_screenings"].create_index(
                [("recruiter_id", ASCENDING), ("job_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_recruiter_screenings_owner_job_created",
            )
            db["interview_sessions"].create_index(
                [("user_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_interview_sessions_user_created",
            )

            # password_resets
            db["password_resets"].create_index(
                [("token_hash", ASCENDING)], unique=True, name="uniq_reset_token_hash"
            )
            db["password_resets"].create_index(
                [("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_reset_expires"
            )

            # revoked_tokens (JWT logout revocation blacklist with TTL)
            db["revoked_tokens"].create_index(
                [("jti", ASCENDING)], unique=True, name="uniq_revoked_jti"
            )
            db["revoked_tokens"].create_index(
                [("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_revoked_expires"
            )

            self._indexes_initialized = True
            logger.info("MongoDB indexes ensured for database '%s'.", db.name)
        except PyMongoError as exc:
            logger.warning("Could not ensure MongoDB indexes: %s", exc)

    def _apply_validators(self, db: Database) -> None:
        validators: dict[str, dict[str, Any]] = {
            "users": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["email", "password_hash", "full_name", "created_at"],
                    "properties": {
                        "email": {"bsonType": "string"},
                        "password_hash": {"bsonType": "string"},
                        "full_name": {"bsonType": "string"},
                        "is_active": {"bsonType": "bool"},
                        "role": {"enum": ["candidate", "recruiter"]},
                    },
                }
            },
            "applications": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "job_title", "company", "status", "created_at"],
                    "properties": {
                        "status": {
                            "enum": [
                                "Interested",
                                "Applied",
                                "Assessment",
                                "Interview",
                                "Rejected",
                                "Offer",
                            ]
                        }
                    },
                }
            },
            "resumes": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "filename", "resume_text", "created_at"],
                    "properties": {"user_id": {"bsonType": "string"}, "filename": {"bsonType": "string"}, "resume_text": {"bsonType": "string"}},
                }
            },
            "jobs": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "job_title", "job_description", "created_at"],
                    "properties": {"user_id": {"bsonType": "string"}, "job_title": {"bsonType": "string"}, "job_description": {"bsonType": "string"}},
                }
            },
            "analyses": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "resume_id", "job_id", "overall_match_score", "created_at"],
                    "properties": {"user_id": {"bsonType": "string"}, "resume_id": {"bsonType": "string"}, "job_id": {"bsonType": "string"}, "overall_match_score": {"bsonType": ["double", "int", "long"]}},
                }
            },
            "password_resets": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "token_hash", "expires_at"],
                    "properties": {"user_id": {"bsonType": "string"}, "token_hash": {"bsonType": "string"}},
                }
            },
            "revoked_tokens": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["jti", "user_id", "expires_at"],
                    "properties": {"jti": {"bsonType": "string"}, "user_id": {"bsonType": "string"}},
                }
            },
            "user_profiles": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "full_name", "email"],
                    "properties": {"user_id": {"bsonType": "string"}, "email": {"bsonType": "string"}},
                }
            },
            "candidate_profiles": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id"],
                    "properties": {"user_id": {"bsonType": "string"}, "preferred_locations": {"bsonType": "array"}},
                }
            },
            "recruiter_profiles": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "company_name"],
                    "properties": {"user_id": {"bsonType": "string"}, "company_name": {"bsonType": "string"}},
                }
            },
            "recruiter_jobs": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["recruiter_id", "job_title", "company", "job_description", "status", "created_at"],
                    "properties": {
                        "recruiter_id": {"bsonType": "string"},
                        "job_title": {"bsonType": "string"},
                        "company": {"bsonType": "string"},
                        "job_description": {"bsonType": "string"},
                        "status": {"enum": ["draft", "published", "closed"]},
                    },
                }
            },
            "saved_jobs": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "job_id", "created_at"],
                    "properties": {"user_id": {"bsonType": "string"}, "job_id": {"bsonType": "string"}},
                }
            },
            "recruiter_screenings": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["recruiter_id", "job_id", "filename", "overall_match_score", "created_at"],
                    "properties": {"recruiter_id": {"bsonType": "string"}, "job_id": {"bsonType": "string"}, "filename": {"bsonType": "string"}, "overall_match_score": {"bsonType": ["double", "int", "long"]}},
                }
            },
            "interview_sessions": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "role", "questions", "created_at"],
                    "properties": {"user_id": {"bsonType": "string"}, "role": {"bsonType": "string"}, "questions": {"bsonType": "array"}},
                }
            },
        }
        existing = set(db.list_collection_names())
        for name, validator in validators.items():
            try:
                if name in existing:
                    db.command({
                        "collMod": name,
                        "validator": validator,
                        "validationLevel": "moderate",
                    })
                else:
                    db.create_collection(
                        name,
                        validator=validator,
                        validationLevel="moderate",
                    )
            except PyMongoError as exc:
                # Collection may appear concurrently, or managed MongoDB may not
                # grant collMod. Application-level Pydantic validation remains active.
                logger.warning("Could not apply validator for %s: %s", name, type(exc).__name__)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
        self._client = None
        self._db = None
        self._indexes_initialized = False

    def reset_for_testing(self, uri: str, db_name: str) -> Database:
        """Reconnect cleanly against an isolated test database."""
        self.close()
        db = self.connect(uri=uri, db_name=db_name)
        self.ensure_indexes()
        return db


db_manager = DatabaseManager()


def get_db() -> Database:
    """FastAPI dependency returning the active MongoDB database instance."""
    return db_manager.get_db()


def get_collection(name: str, db: Database | None = None) -> Collection:
    database = db if db is not None else db_manager.get_db()
    return database[name]


def parse_object_id(value: str) -> ObjectId:
    """Validate and convert a string ID into a MongoDB ObjectId."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError) as exc:
        raise ValueError("Invalid record identifier.") from exc


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert MongoDB ObjectIds and nested values into JSON-safe structures."""
    if doc is None:
        return None
    out: dict[str, Any] = {}
    for key, value in doc.items():
        if key == "_id":
            out["id"] = str(value)
        elif isinstance(value, ObjectId):
            out[key] = str(value)
        elif isinstance(value, dict):
            out[key] = serialize_doc(value)
        elif isinstance(value, list):
            out[key] = [
                serialize_doc(item) if isinstance(item, dict)
                else str(item) if isinstance(item, ObjectId)
                else item
                for item in value
            ]
        else:
            out[key] = value
    return out
