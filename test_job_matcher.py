
from src.job_matcher import match_resume_to_job

resume_text = """
Vaibhav Patil
Computer Science Engineering student.
Python, Java, SQL, Machine Learning,
Pandas, NumPy, MongoDB, FastAPI.
Experience in data analysis and AI projects.
"""

job_description = """
We are looking for a Python Developer
with skills in Python, SQL, Machine Learning,
AWS, Docker, FastAPI and MongoDB.
Knowledge of data analysis is preferred.
"""

resume_skills = [
    "python",
    "java",
    "sql",
    "machine learning",
    "pandas",
    "numpy",
    "mongodb",
    "fastapi"
]

required_skills = [
    "python",
    "sql",
    "machine learning",
    "aws",
    "docker",
    "fastapi",
    "mongodb"
]

result = match_resume_to_job(
    resume_text,
    job_description,
    resume_skills,
    required_skills
)

print("\n========== HIREMATCH AI ==========")
print("Text Similarity:",
      result["text_similarity_score"], "%")

print("Skill Match:",
      result["skill_match_percentage"], "%")

print("\nMissing Skills:")
for skill in result["missing_skills"]:
    print("-", skill)
