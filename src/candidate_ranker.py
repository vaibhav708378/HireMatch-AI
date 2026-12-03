
from src.job_matcher import match_resume_to_job


def rank_candidates(candidates, job_description, required_skills):
    ranked_candidates = []

    for candidate in candidates:

        result = match_resume_to_job(
            resume_text=candidate.get("resume_text", ""),
            job_description=job_description,
            resume_skills=candidate.get("skills", []),
            required_skills=required_skills
        )

        text_score = result["text_similarity_score"]
        skill_score = result["skill_match_percentage"]

        # Combined score: 40% text similarity, 60% skill match
        overall_score = (text_score * 0.4) + (skill_score * 0.6)

        ranked_candidates.append({
            "name": candidate.get("name", "Unknown"),
            "overall_match_score": round(overall_score, 2),
            "text_similarity_score": text_score,
            "skill_match_percentage": skill_score,
            "missing_skills": result["missing_skills"]
        })

    ranked_candidates.sort(
        key=lambda candidate: candidate["overall_match_score"],
        reverse=True
    )

    for rank, candidate in enumerate(ranked_candidates, start=1):
        candidate["rank"] = rank

    return ranked_candidates
