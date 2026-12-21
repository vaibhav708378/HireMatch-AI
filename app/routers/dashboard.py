"""Dashboard analytics routes powered strictly by real MongoDB records."""

from __future__ import annotations

from collections import Counter
from typing import Any

from fastapi import APIRouter, Depends
from pymongo import DESCENDING
from pymongo.database import Database

from app.database import get_db, serialize_doc
from app.routers.applications import ALL_STATUSES
from app.security import get_current_user, require_candidate_user
from src.skill_extractor import get_display_name

router = APIRouter(prefix="/dashboard", tags=["Dashboard"], dependencies=[Depends(require_candidate_user)])


@router.get("/stats")
def get_dashboard_stats(
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    uid = current_user["id"]

    total_resumes = db["resumes"].count_documents({"user_id": uid})
    total_jobs = db["jobs"].count_documents({"user_id": uid})
    total_analyses = db["analyses"].count_documents({"user_id": uid})
    total_applications = db["applications"].count_documents({"user_id": uid})

    # Average score & best matching job from real analyses
    avg_score = 0.0
    best_match: dict[str, Any] | None = None
    if total_analyses > 0:
        agg = list(
            db["analyses"].aggregate(
                [
                    {"$match": {"user_id": uid}},
                    {"$group": {"_id": None, "avg_score": {"$avg": "$overall_match_score"}}},
                ]
            )
        )
        if agg and agg[0].get("avg_score") is not None:
            avg_score = round(float(agg[0]["avg_score"]), 2)

        top_doc = db["analyses"].find_one(
            {"user_id": uid},
            {"job_title": 1, "company": 1, "overall_match_score": 1, "resume_filename": 1, "created_at": 1},
            sort=[("overall_match_score", DESCENDING)],
        )
        best_match = serialize_doc(top_doc)

    # Skills detected across user's resumes
    skill_counter: Counter[str] = Counter()
    for rdoc in db["resumes"].find({"user_id": uid}, {"skills": 1}):
        for sk in rdoc.get("skills", []):
            skill_counter[sk] += 1

    # Missing skills aggregated across user's analyses
    missing_counter: Counter[str] = Counter()
    for adoc in db["analyses"].find({"user_id": uid}, {"missing_skills": 1}):
        for ms in adoc.get("missing_skills", []):
            missing_counter[ms] += 1

    # Application status distribution
    status_counts = {st: 0 for st in ALL_STATUSES}
    for row in db["applications"].aggregate(
        [
            {"$match": {"user_id": uid}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        ]
    ):
        if row["_id"] in status_counts:
            status_counts[row["_id"]] = int(row["count"])

    recent_analyses = [
        serialize_doc(doc)
        for doc in db["analyses"]
        .find(
            {"user_id": uid},
            {
                "resume_id": 1,
                "resume_filename": 1,
                "job_id": 1,
                "job_title": 1,
                "company": 1,
                "overall_match_score": 1,
                "skill_match_percentage": 1,
                "semantic_similarity_score": 1,
                "alignment_band": 1,
                "missing_skills": 1,
                "created_at": 1,
            },
        )
        .sort("created_at", DESCENDING)
        .limit(5)
    ]

    recent_applications = [
        serialize_doc(doc)
        for doc in db["applications"]
        .find(
            {"user_id": uid},
            {"company": 1, "job_title": 1, "status": 1, "application_date": 1, "match_score": 1, "updated_at": 1},
        )
        .sort("updated_at", DESCENDING)
        .limit(5)
    ]

    # Trend series for match score chart (oldest -> newest among latest 10)
    score_trend = [
        {
            "label": f"{(doc.get('job_title') or 'Match')[:14]}",
            "score": doc.get("overall_match_score", 0),
            "skill_match": doc.get("skill_match_percentage", 0),
            "semantic": doc.get("semantic_similarity_score", 0),
        }
        for doc in reversed(
            list(
                db["analyses"]
                .find(
                    {"user_id": uid},
                    {"job_title": 1, "overall_match_score": 1, "skill_match_percentage": 1, "semantic_similarity_score": 1},
                )
                .sort("created_at", DESCENDING)
                .limit(10)
            )
        )
    ]

    return {
        "totals": {
            "resumes_uploaded": total_resumes,
            "jobs_analyzed": total_jobs,
            "analyses_completed": total_analyses,
            "applications_tracked": total_applications,
            "unique_skills_detected": len(skill_counter),
        },
        "average_match_score": avg_score,
        "best_matching_job": best_match,
        "skills_detected": [
            {"name": get_display_name(k), "count": v}
            for k, v in skill_counter.most_common(12)
        ],
        "missing_skills": [
            {"name": k, "count": v}
            for k, v in missing_counter.most_common(10)
        ],
        "application_status_distribution": [
            {"status": st, "count": status_counts[st]} for st in ALL_STATUSES
        ],
        "score_trend": score_trend,
        "recent_analyses": recent_analyses,
        "recent_applications": recent_applications,
    }
