
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def calculate_match_score(resume_text, job_description):
    if not resume_text.strip() or not job_description.strip():
        return 0.0

    documents = [resume_text, job_description]

    vectorizer = TfidfVectorizer(stop_words="english")
    vectors = vectorizer.fit_transform(documents)

    similarity = cosine_similarity(
        vectors[0:1], vectors[1:2]
    )[0][0]

    return round(float(similarity * 100), 2)


def find_missing_skills(resume_skills, required_skills):
    resume_set = {skill.lower() for skill in resume_skills}

    return [
        skill for skill in required_skills
        if skill.lower() not in resume_set
    ]


def calculate_skill_match(resume_skills, required_skills):
    if not required_skills:
        return 0.0

    missing = find_missing_skills(
        resume_skills, required_skills
    )

    matched = len(required_skills) - len(missing)

    return round((matched / len(required_skills)) * 100, 2)


def match_resume_to_job(
    resume_text,
    job_description,
    resume_skills,
    required_skills
):
    text_score = calculate_match_score(
        resume_text, job_description
    )

    missing_skills = find_missing_skills(
        resume_skills, required_skills
    )

    skill_score = calculate_skill_match(
        resume_skills, required_skills
    )

    return {
        "text_similarity_score": text_score,
        "skill_match_percentage": skill_score,
        "missing_skills": missing_skills
    }
