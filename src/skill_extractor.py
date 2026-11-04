
from email.mime import text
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
    """
    Extract skills from the given text based on the predefined skill database.

    Args:
        text (str): Input text.

    Returns:
        list: List of extracted skills.
    """
    skills = []
    text_lower = text.lower()

    for skill in skills:

            pattern = (
                r"(?<![a-z0-9+#.])"
                + re.escape(skill)
                + r"(?![a-z0-9+#.])"
            )

            if re.search(pattern, text_lower):
                skills.append(skill)        

    return skills

def get_all_skills(text):
    """
    Return a flat list of extracted skills.
    """

    grouped_skills = extract_skills(text)

    all_skills = []

    for skills in grouped_skills.values():
        all_skills.extend(skills)

    return all_skills

if __name__ == "__main__":
    sample_text = """
    I am a software engineer with experience in Python, Java, and JavaScript.
    I have worked on web development using React and Node.js.
    I also have knowledge of machine learning and data science using Pandas and NumPy.
    """

    extracted_skills = get_all_skills(sample_text)
    print("Extracted Skills:", extracted_skills)
    print("All Skills:", get_all_skills(sample_text))
    