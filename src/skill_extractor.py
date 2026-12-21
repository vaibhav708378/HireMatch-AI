"""Extensible AI/NLP skill extraction, normalization, and skill-ontology engine.

Preserves existing module API (`SKILL_DATABASE`, `extract_skills`, `get_all_skills`)
while adding alias normalization, false-positive protection for short tokens
('C', 'R'), canonical display formatting, evidence snippets, and transferable
skill relationships.
"""

from __future__ import annotations

import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

# Canonical skill categories (kept lowercase in SKILL_DATABASE for legacy compatibility)
SKILL_DATABASE: dict[str, list[str]] = {
    "Programming Languages": [
        "python", "java", "c", "c++", "c#", "javascript", "typescript",
        "r", "php", "go", "rust", "kotlin", "swift", "scala", "ruby", "dart", "bash",
    ],
    "Web Development": [
        "html", "css", "react", "angular", "vue.js", "next.js",
        "node.js", "express.js", "fastapi", "django", "flask",
        "tailwind css", "bootstrap", "rest api", "graphql", "spring boot",
        "redux", "sass", "webpack", "vite",
    ],
    "Data Science": [
        "machine learning", "deep learning", "data science", "data analysis",
        "pandas", "numpy", "matplotlib", "seaborn", "scikit-learn",
        "statistics", "feature engineering", "data visualization",
        "power bi", "tableau", "excel", "apache spark", "hadoop", "etl",
    ],
    "Databases": [
        "mongodb", "mysql", "postgresql", "sql", "sqlite", "redis",
        "oracle", "dynamodb", "cassandra", "elasticsearch", "firebase",
        "sql server", "neo4j",
    ],
    "AI and NLP": [
        "artificial intelligence", "nlp", "natural language processing",
        "computer vision", "tensorflow", "pytorch", "keras", "spacy",
        "nltk", "hugging face", "transformers", "langchain",
        "llm", "generative ai", "opencv", "sentence transformers",
    ],
    "Cloud and Tools": [
        "aws", "azure", "google cloud", "docker", "kubernetes",
        "git", "github", "gitlab", "linux", "ci/cd", "jenkins",
        "terraform", "ansible", "nginx", "postman", "jira",
        "github actions", "vercel", "netlify", "heroku",
    ],
    "Testing and Engineering": [
        "pytest", "junit", "jest", "selenium", "cypress", "unit testing",
        "pydantic", "sqlalchemy", "jwt", "oauth", "microservices",
        "system design", "data structures", "algorithms", "oop",
        "agile", "scrum", "streamlit",
    ],
    "Soft Skills": [
        "communication", "written communication", "verbal communication", "leadership",
        "teamwork", "collaboration", "problem solving", "critical thinking",
        "adaptability", "time management", "organization", "creativity",
        "stakeholder management", "mentoring", "conflict resolution", "presentation skills",
        "decision making", "attention to detail", "negotiation", "empathy",
    ],
}

RECRUITMENT_SKILL_CATEGORIES = (
    "Programming Languages", "Web Development", "Data Science", "Artificial Intelligence",
    "Machine Learning", "Databases", "Cloud Computing", "DevOps", "Soft Skills",
)
MACHINE_LEARNING_SKILLS = {"machine learning", "deep learning", "scikit-learn", "tensorflow", "pytorch", "keras", "xgboost", "lightgbm"}
CLOUD_SKILLS = {"aws", "azure", "google cloud", "heroku", "vercel", "netlify", "firebase", "dynamodb"}
DEVOPS_SKILLS = {"docker", "kubernetes", "ci/cd", "jenkins", "terraform", "ansible", "nginx", "github actions", "linux", "helm", "prometheus", "grafana"}


def classify_recruitment_skills(skills: list[str]) -> dict[str, list[str]]:
    """Map extracted skill keys to the platform's stable nine-category view."""
    result = {category: [] for category in RECRUITMENT_SKILL_CATEGORIES}
    for raw_skill in skills:
        skill = normalize_skill(raw_skill)
        legacy_category = SKILL_TO_CATEGORY.get(skill, "")
        if skill in MACHINE_LEARNING_SKILLS:
            target = "Machine Learning"
        elif skill in CLOUD_SKILLS:
            target = "Cloud Computing"
        elif skill in DEVOPS_SKILLS:
            target = "DevOps"
        elif legacy_category in {"Programming Languages", "Web Development", "Data Science", "Databases", "Soft Skills"}:
            target = legacy_category
        elif legacy_category == "AI and NLP":
            target = "Artificial Intelligence"
        else:
            continue
        result[target].append(get_display_name(skill))
    return {category: values for category, values in result.items() if values}

# Clean display casing for canonical skills
DISPLAY_NAMES: dict[str, str] = {
    "python": "Python",
    "java": "Java",
    "c": "C",
    "c++": "C++",
    "c#": "C#",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "r": "R",
    "php": "PHP",
    "go": "Go",
    "rust": "Rust",
    "kotlin": "Kotlin",
    "swift": "Swift",
    "scala": "Scala",
    "ruby": "Ruby",
    "dart": "Dart",
    "bash": "Bash",
    "html": "HTML",
    "css": "CSS",
    "react": "React",
    "angular": "Angular",
    "vue.js": "Vue.js",
    "next.js": "Next.js",
    "node.js": "Node.js",
    "express.js": "Express.js",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "tailwind css": "Tailwind CSS",
    "bootstrap": "Bootstrap",
    "rest api": "REST API",
    "graphql": "GraphQL",
    "spring boot": "Spring Boot",
    "redux": "Redux",
    "sass": "Sass",
    "webpack": "Webpack",
    "vite": "Vite",
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "data science": "Data Science",
    "data analysis": "Data Analysis",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "matplotlib": "Matplotlib",
    "seaborn": "Seaborn",
    "scikit-learn": "Scikit-learn",
    "statistics": "Statistics",
    "feature engineering": "Feature Engineering",
    "data visualization": "Data Visualization",
    "power bi": "Power BI",
    "tableau": "Tableau",
    "excel": "Excel",
    "apache spark": "Apache Spark",
    "hadoop": "Hadoop",
    "etl": "ETL",
    "mongodb": "MongoDB",
    "mysql": "MySQL",
    "postgresql": "PostgreSQL",
    "sql": "SQL",
    "sqlite": "SQLite",
    "redis": "Redis",
    "oracle": "Oracle",
    "dynamodb": "DynamoDB",
    "cassandra": "Cassandra",
    "elasticsearch": "Elasticsearch",
    "firebase": "Firebase",
    "sql server": "SQL Server",
    "neo4j": "Neo4j",
    "artificial intelligence": "Artificial Intelligence",
    "nlp": "NLP",
    "natural language processing": "Natural Language Processing",
    "computer vision": "Computer Vision",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "keras": "Keras",
    "spacy": "spaCy",
    "nltk": "NLTK",
    "hugging face": "Hugging Face",
    "transformers": "Transformers",
    "langchain": "LangChain",
    "llm": "LLM",
    "generative ai": "Generative AI",
    "opencv": "OpenCV",
    "sentence transformers": "Sentence Transformers",
    "aws": "AWS",
    "azure": "Azure",
    "google cloud": "Google Cloud",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "git": "Git",
    "github": "GitHub",
    "gitlab": "GitLab",
    "linux": "Linux",
    "ci/cd": "CI/CD",
    "jenkins": "Jenkins",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "nginx": "Nginx",
    "postman": "Postman",
    "jira": "Jira",
    "github actions": "GitHub Actions",
    "vercel": "Vercel",
    "netlify": "Netlify",
    "heroku": "Heroku",
    "pytest": "Pytest",
    "junit": "JUnit",
    "jest": "Jest",
    "selenium": "Selenium",
    "cypress": "Cypress",
    "unit testing": "Unit Testing",
    "pydantic": "Pydantic",
    "sqlalchemy": "SQLAlchemy",
    "jwt": "JWT",
    "oauth": "OAuth",
    "microservices": "Microservices",
    "system design": "System Design",
    "data structures": "Data Structures",
    "algorithms": "Algorithms",
    "oop": "OOP",
    "agile": "Agile",
    "scrum": "Scrum",
    "streamlit": "Streamlit",
}

# Alias/synonym mapping -> canonical lowercase skill key
SKILL_ALIASES: dict[str, str] = {
    "reactjs": "react",
    "react.js": "react",
    "react js": "react",
    "angularjs": "angular",
    "angular.js": "angular",
    "vuejs": "vue.js",
    "vue": "vue.js",
    "vue js": "vue.js",
    "nextjs": "next.js",
    "next js": "next.js",
    "nodejs": "node.js",
    "node js": "node.js",
    "node": "node.js",
    "expressjs": "express.js",
    "express": "express.js",
    "express js": "express.js",
    "html5": "html",
    "css3": "css",
    "tailwindcss": "tailwind css",
    "tailwind": "tailwind css",
    "rest apis": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "restful": "rest api",
    "restful services": "rest api",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "scipy-learn": "scikit-learn",
    "ml": "machine learning",
    "dl": "deep learning",
    "data analytics": "data analysis",
    "powerbi": "power bi",
    "pyspark": "apache spark",
    "spark": "apache spark",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "postgres": "postgresql",
    "psql": "postgresql",
    "mongo": "mongodb",
    "mongo db": "mongodb",
    "ms sql": "sql server",
    "mssql": "sql server",
    "mysql db": "mysql",
    "structured query language": "sql",
    "golang": "go",
    "cpp": "c++",
    "cplusplus": "c++",
    "csharp": "c#",
    "c sharp": "c#",
    "shell scripting": "bash",
    "shell": "bash",
    "amazon web services": "aws",
    "microsoft azure": "azure",
    "gcp": "google cloud",
    "google cloud platform": "google cloud",
    "k8s": "kubernetes",
    "cicd": "ci/cd",
    "ci cd": "ci/cd",
    "continuous integration": "ci/cd",
    "git hub": "github",
    "ubuntu": "linux",
    "huggingface": "hugging face",
    "llms": "llm",
    "large language models": "llm",
    "large language model": "llm",
    "gen ai": "generative ai",
    "genai": "generative ai",
    "open cv": "opencv",
    "sentence-transformers": "sentence transformers",
    "sbert": "sentence transformers",
    "py.test": "pytest",
    "unit tests": "unit testing",
    "dsa": "data structures",
    "object oriented programming": "oop",
    "object-oriented programming": "oop",
    "json web token": "jwt",
    "json web tokens": "jwt",
    "fast api": "fastapi",
    "springboot": "spring boot",
    "tf": "tensorflow",
    "torch": "pytorch",
    "js": "javascript",
    "ts": "typescript",
}

# Skills categorized as Frameworks and Libraries for structured resume parsing
FRAMEWORKS_AND_LIBRARIES: set[str] = {
    "react", "angular", "vue.js", "next.js", "node.js", "express.js",
    "fastapi", "django", "flask", "tailwind css", "bootstrap", "spring boot",
    "redux", "pandas", "numpy", "matplotlib", "seaborn", "scikit-learn",
    "tensorflow", "pytorch", "keras", "spacy", "nltk", "hugging face",
    "transformers", "langchain", "opencv", "sentence transformers",
    "pydantic", "sqlalchemy", "pytest", "junit", "jest", "selenium", "cypress",
    "streamlit",
}

# Transferable / related skill graph (bidirectional lookups handled in helper)
SKILL_RELATIONS: dict[str, set[str]] = {
    "fastapi": {"flask", "django", "express.js", "node.js", "rest api", "pydantic", "python"},
    "flask": {"fastapi", "django", "rest api", "python"},
    "django": {"fastapi", "flask", "rest api", "python", "sqlalchemy"},
    "express.js": {"node.js", "fastapi", "flask", "rest api", "javascript"},
    "spring boot": {"java", "rest api", "microservices"},
    "react": {"angular", "vue.js", "next.js", "javascript", "typescript", "redux", "html", "css"},
    "angular": {"react", "vue.js", "typescript", "javascript", "html", "css"},
    "vue.js": {"react", "angular", "next.js", "javascript", "typescript"},
    "next.js": {"react", "node.js", "typescript", "javascript", "tailwind css"},
    "tailwind css": {"css", "bootstrap", "sass", "html"},
    "bootstrap": {"css", "tailwind css", "html"},
    "postgresql": {"mysql", "sql", "sqlite", "sql server", "oracle"},
    "mysql": {"postgresql", "sql", "sqlite", "sql server", "oracle"},
    "sqlite": {"sql", "mysql", "postgresql"},
    "sql server": {"sql", "mysql", "postgresql", "oracle"},
    "mongodb": {"dynamodb", "cassandra", "redis", "elasticsearch", "firebase"},
    "dynamodb": {"mongodb", "cassandra", "aws"},
    "redis": {"mongodb", "elasticsearch"},
    "aws": {"azure", "google cloud", "docker", "kubernetes", "terraform"},
    "azure": {"aws", "google cloud", "docker", "kubernetes"},
    "google cloud": {"aws", "azure", "docker", "kubernetes"},
    "docker": {"kubernetes", "linux", "ci/cd", "aws", "jenkins"},
    "kubernetes": {"docker", "aws", "azure", "google cloud", "terraform", "ci/cd"},
    "ci/cd": {"jenkins", "github actions", "docker", "git", "gitlab"},
    "github actions": {"ci/cd", "jenkins", "github", "git"},
    "jenkins": {"ci/cd", "github actions", "docker"},
    "github": {"git", "gitlab", "github actions"},
    "gitlab": {"git", "github", "ci/cd"},
    "pytorch": {"tensorflow", "keras", "deep learning", "scikit-learn"},
    "tensorflow": {"pytorch", "keras", "deep learning", "scikit-learn"},
    "keras": {"tensorflow", "pytorch", "deep learning"},
    "scikit-learn": {"machine learning", "pandas", "numpy", "data science", "tensorflow", "pytorch"},
    "machine learning": {"deep learning", "data science", "scikit-learn", "statistics", "feature engineering"},
    "deep learning": {"machine learning", "tensorflow", "pytorch", "keras", "computer vision", "nlp"},
    "nlp": {"natural language processing", "spacy", "nltk", "transformers", "hugging face", "llm"},
    "natural language processing": {"nlp", "spacy", "nltk", "transformers", "hugging face", "llm"},
    "spacy": {"nltk", "nlp", "natural language processing", "hugging face"},
    "nltk": {"spacy", "nlp", "natural language processing"},
    "transformers": {"hugging face", "pytorch", "nlp", "llm", "sentence transformers"},
    "langchain": {"llm", "generative ai", "hugging face", "nlp"},
    "llm": {"generative ai", "langchain", "transformers", "hugging face", "nlp"},
    "generative ai": {"llm", "langchain", "transformers", "deep learning"},
    "sentence transformers": {"transformers", "hugging face", "nlp", "scikit-learn"},
    "data analysis": {"data science", "pandas", "numpy", "sql", "power bi", "tableau", "excel", "statistics"},
    "data science": {"data analysis", "machine learning", "pandas", "numpy", "scikit-learn", "statistics"},
    "power bi": {"tableau", "data visualization", "excel", "sql", "data analysis"},
    "tableau": {"power bi", "data visualization", "excel", "sql", "data analysis"},
    "matplotlib": {"seaborn", "data visualization", "pandas", "numpy"},
    "seaborn": {"matplotlib", "data visualization", "pandas"},
    "javascript": {"typescript", "node.js", "react", "html", "css"},
    "typescript": {"javascript", "react", "angular", "node.js", "next.js"},
    "c++": {"c", "java", "data structures", "algorithms", "oop"},
    "c": {"c++", "linux", "data structures"},
    "java": {"kotlin", "spring boot", "oop", "c++", "data structures"},
    "pytest": {"unit testing", "python", "junit", "jest"},
    "jest": {"unit testing", "cypress", "javascript", "typescript"},
    "selenium": {"cypress", "unit testing", "python", "java"},
    "cypress": {"selenium", "jest", "javascript"},
    "graphql": {"rest api", "node.js", "apollo"},
    "rest api": {"fastapi", "flask", "django", "express.js", "graphql"},
    "oop": {"java", "python", "c++", "c#"},
    "data structures": {"algorithms", "python", "java", "c++"},
    "algorithms": {"data structures", "python", "java", "c++"},
}

# Build reverse lookup: canonical skill -> category
SKILL_TO_CATEGORY: dict[str, str] = {}
for _cat, _skills in SKILL_DATABASE.items():
    for _skill in _skills:
        SKILL_TO_CATEGORY[_skill] = _cat

# Aliases strictly unsafe to match in raw prose when lowercase (avoid "go", "js" noise)
_STRICT_CASE_OR_CONTEXT_TOKENS = {"c", "r", "go"}


def register_custom_skills(category: str, skills: list[str], aliases: dict[str, str] | None = None) -> None:
    """Extend the skill dictionary dynamically at runtime."""
    bucket = SKILL_DATABASE.setdefault(category, [])
    for skill in skills:
        norm = skill.strip().lower()
        if norm and norm not in bucket:
            bucket.append(norm)
            SKILL_TO_CATEGORY[norm] = category
            DISPLAY_NAMES.setdefault(norm, skill.strip())
    if aliases:
        for alias, target in aliases.items():
            SKILL_ALIASES[alias.strip().lower()] = target.strip().lower()


def load_custom_skills_file(path: str | Path) -> int:
    """Optionally load custom skill definitions from a JSON file."""
    file_path = Path(path)
    if not file_path.exists():
        return 0
    data = json.loads(file_path.read_text(encoding="utf-8"))
    count = 0
    for cat, entries in data.get("categories", {}).items():
        register_custom_skills(cat, entries)
        count += len(entries)
    for alias, target in data.get("aliases", {}).items():
        SKILL_ALIASES[alias.strip().lower()] = target.strip().lower()
    return count


def normalize_skill(skill: str) -> str:
    """Normalize a skill string or alias to its canonical lowercase key."""
    if not skill:
        return ""
    cleaned = re.sub(r"\s+", " ", skill.strip().lower())
    cleaned = cleaned.strip(".,;:()[]{}")
    return SKILL_ALIASES.get(cleaned, cleaned)


def get_display_name(skill: str) -> str:
    """Return clean display casing for a canonical skill key."""
    norm = normalize_skill(skill)
    if norm in DISPLAY_NAMES:
        return DISPLAY_NAMES[norm]
    return norm.title() if len(norm) > 3 else norm.upper()


def _matches_special_token(term: str, original_text: str) -> list[re.Match[str]]:
    """Reduce false positives for ultra-short language tokens ('C', 'R', 'Go')."""
    matches: list[re.Match[str]] = []

    if term == "c":
        # Match uppercase standalone 'C' avoiding C++, C#, C:, C/O, initials like 'A. C.'
        pattern = re.compile(
            r"(?<![A-Za-z0-9_.])C(?![+#A-Za-z0-9_:/]|(?:\.\s*[A-Z]))"
        )
        for m in pattern.finditer(original_text):
            ctx = original_text[max(0, m.start() - 25): min(len(original_text), m.end() + 25)]
            # Skip middle initials or vitamin/grade references
            if re.search(r"\b(vitamin|grade|section|part|appendix|option)\s+$", ctx[: m.start() - max(0, m.start() - 25)], re.I):
                continue
            if re.search(r"^\s+[A-Z][a-z]+", original_text[m.end(): m.end() + 15]):
                # Check if immediately preceded by comma/colon/and/languages (tech list)
                prefix = original_text[max(0, m.start() - 20): m.start()]
                if not re.search(r"(?:,|/|:|\band\b|\blanguages?\b|\bc\+\+|\bjava|\bpython)", prefix, re.I):
                    continue
            matches.append(m)
        return matches

    if term == "r":
        # Match uppercase 'R' in technical context (avoid 'R&D', 'R. Sharma', 'R.')
        pattern = re.compile(r"(?<![A-Za-z0-9_.])R(?![A-Za-z0-9_&/]|(?:\.\s*[A-Z]))")
        for m in pattern.finditer(original_text):
            window = original_text[max(0, m.start() - 30): min(len(original_text), m.end() + 30)]
            if re.search(r"(?:python|sql|rstudio|shiny|statistics|analytics|languages?|skills?|pandas|tableau|power bi|matlab|,)", window, re.I):
                matches.append(m)
        return matches

    if term == "go":
        # Avoid matching lowercase English verb "go" ("go to", "go through")
        pattern = re.compile(r"(?<![A-Za-z0-9_.])(?:Go|Golang)(?![A-Za-z0-9_])")
        for m in pattern.finditer(original_text):
            after = original_text[m.end(): m.end() + 15].lower()
            if re.match(r"^\s+(?:to|through|ahead|live|back|on|beyond|with|from|into)\b", after):
                continue
            matches.append(m)
        return matches

    return matches


def _build_pattern(term: str) -> re.Pattern[str]:
    escaped = re.escape(term)
    return re.compile(rf"(?<![a-z0-9+#]){escaped}(?![a-z0-9+#])", re.IGNORECASE)


def _find_term_matches(term: str, text: str) -> list[re.Match[str]]:
    if term in _STRICT_CASE_OR_CONTEXT_TOKENS:
        return _matches_special_token(term, text)
    if term in {"ml", "dl", "nlp", "llm", "js", "ts", "tf", "aws", "gcp", "oop", "etl", "jwt", "sql"}:
        # Short acronyms: require word boundary, and avoid bare lowercase 'go'/'tf' confusion
        if term == "tf":
            return list(re.finditer(r"(?<![A-Za-z0-9])TF(?![A-Za-z0-9])", text))
        if term == "js":
            return list(re.finditer(r"(?<![A-Za-z0-9.])(?:JS|js)(?![A-Za-z0-9])", text))
        if term == "ts":
            return list(re.finditer(r"(?<![A-Za-z0-9.])TS(?![A-Za-z0-9])", text))
        if term == "ml":
            return list(re.finditer(r"(?<![A-Za-z0-9])ML(?![A-Za-z0-9])", text))
        if term == "dl":
            return list(re.finditer(r"(?<![A-Za-z0-9])DL(?![A-Za-z0-9])", text))
    return list(_build_pattern(term).finditer(text))


def extract_skills_detailed(text: str) -> dict[str, Any]:
    """Extract normalized, deduplicated, categorized skills with mention metadata.

    NOTE: Mentioning a skill does not imply verified proficiency. Each skill
    includes its category, canonical display name, mention count, and whether
    it was matched via alias.
    """
    if not text or not text.strip():
        return {
            "skills": [],
            "display_skills": [],
            "categorized_skills": {},
            "categorized_display": {},
            "recruitment_categories": {},
            "frameworks_and_libraries": [],
            "details": [],
        }

    # Gather canonical + alias matches keyed by canonical lowercase skill
    found: dict[str, dict[str, Any]] = {}

    # 1. Check canonical terms
    for category, skills in SKILL_DATABASE.items():
        for skill in skills:
            matches = _find_term_matches(skill, text)
            if matches:
                entry = found.setdefault(
                    skill,
                    {
                        "key": skill,
                        "name": get_display_name(skill),
                        "category": category,
                        "mentions": 0,
                        "matched_terms": set(),
                    },
                )
                entry["mentions"] += len(matches)
                for m in matches:
                    entry["matched_terms"].add(m.group(0))

    # 2. Check aliases -> map to canonical skill
    for alias, canonical in SKILL_ALIASES.items():
        if canonical not in SKILL_TO_CATEGORY:
            continue
        matches = _find_term_matches(alias, text)
        if matches:
            category = SKILL_TO_CATEGORY[canonical]
            entry = found.setdefault(
                canonical,
                {
                    "key": canonical,
                    "name": get_display_name(canonical),
                    "category": category,
                    "mentions": 0,
                    "matched_terms": set(),
                },
            )
            entry["mentions"] += len(matches)
            for m in matches:
                entry["matched_terms"].add(m.group(0))

    # 3. Special alias harmonization: nlp <-> natural language processing
    if "nlp" in found and "natural language processing" in found:
        # Keep both keys normalized cleanly? Deduplicate by preferring NLP display note?
        # Keep "nlp" as alias for clarity only when both appear: merge mentions into "nlp"
        found["nlp"]["mentions"] += found["natural language processing"]["mentions"]
        found["nlp"]["matched_terms"].update(found["natural language processing"]["matched_terms"])
        del found["natural language processing"]
    elif "natural language processing" in found:
        data = found.pop("natural language processing")
        data["key"] = "nlp"
        data["name"] = "NLP"
        found["nlp"] = data

    categorized_skills: dict[str, list[str]] = {}
    categorized_display: dict[str, list[str]] = {}
    ordered_keys: list[str] = []
    ordered_display: list[str] = []
    details: list[dict[str, Any]] = []

    for category, cat_skills in SKILL_DATABASE.items():
        cat_keys: list[str] = []
        cat_disp: list[str] = []
        for skill in cat_skills:
            if skill in found:
                entry = found[skill]
                cat_keys.append(skill)
                cat_disp.append(entry["name"])
                ordered_keys.append(skill)
                ordered_display.append(entry["name"])
                details.append(
                    {
                        "key": entry["key"],
                        "name": entry["name"],
                        "category": entry["category"],
                        "mentions": entry["mentions"],
                        "matched_terms": sorted(entry["matched_terms"]),
                    }
                )
        if cat_keys:
            categorized_skills[category] = cat_keys
            categorized_display[category] = cat_disp

    frameworks = [
        get_display_name(s) for s in ordered_keys if s in FRAMEWORKS_AND_LIBRARIES
    ]

    return {
        "skills": ordered_keys,
        "display_skills": ordered_display,
        "categorized_skills": categorized_skills,
        "categorized_display": categorized_display,
        "recruitment_categories": classify_recruitment_skills(ordered_keys),
        "frameworks_and_libraries": frameworks,
        "details": details,
    }


def extract_skills(text: str) -> dict[str, list[str]]:
    """Extract skills grouped by category (backwards-compatible lowercase keys)."""
    return extract_skills_detailed(text)["categorized_skills"]


def get_all_skills(text: str) -> list[str]:
    """Return all deduplicated extracted skills as a flat list."""
    return extract_skills_detailed(text)["skills"]


def get_related_skills(skill: str) -> set[str]:
    """Return transferable/related skills for a canonical skill."""
    norm = normalize_skill(skill)
    if norm == "natural language processing":
        norm = "nlp"
    related: set[str] = set(SKILL_RELATIONS.get(norm, set()))
    for src_skill, neighbors in SKILL_RELATIONS.items():
        if norm in neighbors:
            related.add(src_skill)
    related.discard(norm)
    return related


def get_skill_taxonomy() -> dict[str, list[str]]:
    """Return a copy of the skill taxonomy with display names."""
    return {
        cat: [get_display_name(s) for s in skills]
        for cat, skills in deepcopy(SKILL_DATABASE).items()
    }
