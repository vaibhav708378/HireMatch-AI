
from src.candidate_ranker import rank_candidates

job_description = """
We are hiring a Python Developer.
Required skills: Python, SQL, Machine Learning,
FastAPI, MongoDB, AWS and Docker.
"""

required_skills = [
    "python",
    "sql",
    "machine learning",
    "fastapi",
    "mongodb",
    "aws",
    "docker"
]

candidates = [
    {
        "name": "Candidate A",
        "resume_text": """
        Python developer with SQL, Machine Learning,
        FastAPI, MongoDB, AWS and Docker experience.
        Developed backend applications.
        """,
        "skills": [
            "python", "sql", "machine learning",
            "fastapi", "mongodb", "aws", "docker"
        ]
    },
    {
        "name": "Candidate B",
        "resume_text": """
        Java developer with HTML, CSS, React,
        JavaScript and frontend development experience.
        """,
        "skills": [
            "java", "html", "css", "react", "javascript"
        ]
    },
    {
        "name": "Candidate C",
        "resume_text": """
        Python developer with SQL, FastAPI,
        MongoDB and machine learning experience.
        """,
        "skills": [
            "python", "sql", "fastapi",
            "mongodb", "machine learning"
        ]
    }
]

results = rank_candidates(
    candidates,
    job_description,
    required_skills
)

print("\n========== HIREMATCH AI RANKING ==========")

for candidate in results:
    print("\nRank:", candidate["rank"])
    print("Name:", candidate["name"])
    print("Overall Score:", candidate["overall_match_score"], "%")
    print("Text Similarity:", candidate["text_similarity_score"], "%")
    print("Skill Match:", candidate["skill_match_percentage"], "%")
    print("Missing Skills:", candidate["missing_skills"])
    print("------------------------------------------")
