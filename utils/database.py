
import os
from pathlib import Path
from datetime import datetime, timezone

from pymongo import MongoClient
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME")

if not MONGODB_URI or not DATABASE_NAME:
    raise ValueError(
        f"MongoDB configuration missing. Check: {ENV_PATH}"
    )


client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=5000
)

db = client[DATABASE_NAME]


candidates_collection = db["candidates"]
jobs_collection = db["jobs"]
match_results_collection = db["match_results"]


def test_connection():
    try:
        client.admin.command("ping")
        print("MongoDB connected successfully!")
        print("Database:", DATABASE_NAME)
        return True

    except Exception as error:
        print("MongoDB connection failed:", error)
        return False


def insert_candidate(candidate):
    candidate["created_at"] = datetime.now(timezone.utc)
    return candidates_collection.insert_one(candidate)


def get_candidates():
    return list(candidates_collection.find({}, {"resume_text": 0}))


def insert_job(job):
    job["created_at"] = datetime.now(timezone.utc)
    return jobs_collection.insert_one(job)


def save_match_result(result):
    result["created_at"] = datetime.now(timezone.utc)
    return match_results_collection.insert_one(result)


if __name__ == "__main__":
    test_connection()
    client.close()
