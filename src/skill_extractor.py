
import re

SKILL_DATABASE = {
    "Programming Languages": [
        "python", "java", "c", "c++", "javascript",
        "typescript", "r", "php", "go"
    ],

    "Web Development": [
        "html", "css", "react", "angular",
        "node.js", "fastapi", "django", "flask"
    ],

    "Data Science": [
        "machine learning", "deep learning",
        "data science", "pandas", "numpy",
        "matplotlib", "seaborn", "scikit-learn"
    ],

    "Databases": [
        "mongodb", "mysql", "postgresql",
        "sql", "sqlite", "redis"
    ],

    "AI and NLP": [
        "artificial intelligence", "nlp",
        "natural language processing",
        "computer vision", "tensorflow",
        "pytorch", "spacy", "nltk"
    ],

    "Cloud and Tools": [
        "aws", "azure", "google cloud",
        "docker", "git", "github", "linux"
    ]
}


def extract_skills(text):
    """Extract skills grouped by category."""

    text = text.lower()
    extracted = {}

    for category, skills in SKILL_DATABASE.items():

        matched_skills = []

        for skill in skills:

            pattern = (
                r"(?<![a-z0-9+#.])"
                + re.escape(skill)
                + r"(?![a-z0-9+#.])"
            )

            if re.search(pattern, text):
                matched_skills.append(skill)

        if matched_skills:
            extracted[category] = matched_skills

    return extracted


def get_all_skills(text):
    """Return all extracted skills as a list."""

    grouped_skills = extract_skills(text)

    all_skills = []

    for skills in grouped_skills.values():
        all_skills.extend(skills)

    return all_skills
