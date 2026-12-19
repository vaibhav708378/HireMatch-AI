"""Job Description Analyzer using NLP and structured requirement extraction."""

from __future__ import annotations

import re
from typing import Any

from src.skill_extractor import extract_skills_detailed, get_display_name
from src.text_preprocessing import clean_raw_text, extract_keywords

PREFERRED_MARKERS = re.compile(
    r"(preferred|nice[- ]to[- ]have|bonus|plus|desired|optional|good to have|advantage|familiarity with)",
    re.IGNORECASE,
)
REQUIRED_MARKERS = re.compile(
    r"(required|must have|requirements|qualifications|essential|mandatory|proficient in|experience with)",
    re.IGNORECASE,
)
RESPONSIBILITY_HEADERS = re.compile(
    r"^(responsibilities|what you will do|key responsibilities|role & responsibilities|duties|job duties|your role)\s*:?$",
    re.IGNORECASE,
)
SECTION_STOP_HEADERS = re.compile(
    r"^(requirements|qualifications|preferred|bonus|nice to have|skills|benefits|about us|compensation|education|how to apply)\s*:?$",
    re.IGNORECASE,
)

EDUCATION_LEVEL_RULES: list[tuple[str, str, int]] = [
    ("PhD / Doctorate", r"\b(ph\.?d\.?|doctorate|doctor of philosophy)\b", 4),
    ("Master's Degree", r"\b(m\.?tech\.?|m\.?e\.?|m\.?s\.?|m\.?sc\.?|m\.?c\.?a\.?|mba|master(?:'s)?)\b", 3),
    ("Bachelor's Degree", r"\b(b\.?tech\.?|b\.?e\.?|b\.?s\.?|b\.?sc\.?|b\.?c\.?a\.?|bachelor(?:'s)?|undergraduate degree)\b", 2),
    ("Diploma / Associate", r"\b(associate(?:'s)? degree|diploma)\b", 1),
]

COMPETENCY_PATTERNS: dict[str, list[str]] = {
    "Backend & API Engineering": ["api", "rest", "graphql", "backend", "microservices", "server", "fastapi", "django", "flask", "node.js"],
    "Frontend & UI Development": ["frontend", "ui", "ux", "responsive", "react", "angular", "vue", "html", "css", "accessibility"],
    "Data Science & ML Modeling": ["machine learning", "deep learning", "model", "analytics", "data science", "pandas", "scikit-learn", "prediction", "nlp"],
    "Database & Data Modeling": ["database", "schema", "sql", "mongodb", "postgresql", "mysql", "query optimization", "etl", "pipeline"],
    "Cloud & DevOps": ["cloud", "aws", "azure", "google cloud", "docker", "kubernetes", "ci/cd", "deployment", "monitoring", "linux"],
    "Testing & Code Quality": ["testing", "unit test", "pytest", "jest", "automation", "code review", "quality", "debugging", "security"],
    "Collaboration & Delivery": ["agile", "scrum", "cross-functional", "stakeholder", "documentation", "mentoring", "leadership", "communication"],
}


def _extract_experience_requirement(text: str, explicit_input: str | None = None) -> dict[str, Any]:
    """Extract min/max required years and seniority level honestly."""
    source = f"{explicit_input or ''}\n{text}".strip()

    # Check explicit range first (e.g., 2-4 years, 3 to 5 years)
    range_match = re.search(
        r"\b(\d{1,2})\s*(?:[-–—]|to)\s*(\d{1,2})\s*\+?\s*(?:years?|yrs?)",
        source,
        re.IGNORECASE,
    )
    if range_match:
        min_y, max_y = int(range_match.group(1)), int(range_match.group(2))
        if min_y <= max_y <= 30:
            return {
                "min_years": float(min_y),
                "max_years": float(max_y),
                "label": f"{min_y}-{max_y} years",
                "level": _infer_level(min_y, source),
            }

    single_match = re.search(
        r"\b(\d{1,2})\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+relevant|\s+experience|\s+hands-on)?",
        source,
        re.IGNORECASE,
    )
    if single_match:
        min_y = int(single_match.group(1))
        if min_y <= 30:
            return {
                "min_years": float(min_y),
                "max_years": None,
                "label": f"{min_y}+ years",
                "level": _infer_level(min_y, source),
            }

    if re.search(r"\b(fresher|fresh graduate|entry[- ]level|new grad|0\s*years?|intern(?:ship)?)\b", source, re.IGNORECASE):
        is_intern = bool(re.search(r"\bintern(?:ship)?\b", source, re.IGNORECASE))
        return {
            "min_years": 0.0,
            "max_years": 1.0,
            "label": "Internship / Entry-level" if is_intern else "Fresher / Entry-level (0-1 yrs)",
            "level": "intern" if is_intern else "entry",
        }

    return {
        "min_years": None,
        "max_years": None,
        "label": "Not specified",
        "level": _infer_level(None, source),
    }


def _infer_level(min_years: int | None, text: str) -> str:
    low = text.lower()
    if min_years is not None:
        if min_years == 0:
            return "entry"
        if min_years <= 2:
            return "junior"
        if min_years <= 5:
            return "mid"
        return "senior"
    if "intern" in low:
        return "intern"
    if any(k in low for k in ("principal", "staff", "lead", "senior", "sr.")):
        return "senior"
    if any(k in low for k in ("junior", "jr.", "entry level", "fresher")):
        return "junior"
    return "not_specified"


def _extract_education_requirements(text: str) -> dict[str, Any]:
    detected_levels: list[tuple[str, int]] = []
    for label, pattern, rank in EDUCATION_LEVEL_RULES:
        if re.search(pattern, text, re.IGNORECASE):
            detected_levels.append((label, rank))

    fields: list[str] = []
    field_patterns = [
        ("Computer Science", r"\bcomputer science|\bcs\b"),
        ("Information Technology", r"\binformation technology|\bsoftware engineering\b"),
        ("Data Science / AI", r"\bdata science\b|\bartificial intelligence\b|\bmachine learning\b"),
        ("Mathematics / Statistics", r"\bmathematics\b|\bstatistics\b"),
        ("Engineering", r"\bengineering\b"),
    ]
    for label, pat in field_patterns:
        if re.search(pat, text, re.IGNORECASE):
            fields.append(label)

    if detected_levels:
        # Minimum stated degree level (lowest rank if "Bachelor's or Master's")
        min_level, min_rank = sorted(detected_levels, key=lambda x: x[1])[0]
        return {
            "required_degree": min_level,
            "degree_rank": min_rank,
            "mentioned_degrees": [lvl for lvl, _r in detected_levels],
            "fields": fields,
            "summary": f"{min_level}" + (f" in {', '.join(fields[:3])}" if fields else ""),
        }

    return {
        "required_degree": None,
        "degree_rank": 0,
        "mentioned_degrees": [],
        "fields": fields,
        "summary": "Not specified",
    }


def _extract_responsibilities(text: str) -> list[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    in_section = False
    collected: list[str] = []

    for line in lines:
        cleaned_header = re.sub(r"[:\-–—*#]+$", "", line).strip()
        if RESPONSIBILITY_HEADERS.match(cleaned_header):
            in_section = True
            continue
        if in_section and SECTION_STOP_HEADERS.match(cleaned_header):
            break
        if in_section:
            item = re.sub(r"^[\s\-*•▪●◦\d.)]+", "", line).strip()
            if len(item) >= 12:
                collected.append(item)

    # Fallback: capture action-verb bullet points if no explicit heading existed
    if not collected:
        for line in lines:
            if re.match(r"^[-*•▪●◦]\s+", line):
                item = re.sub(r"^[-*•▪●◦]\s+", "", line).strip()
                if len(item) >= 15 and not PREFERRED_MARKERS.search(item[:25]):
                    collected.append(item)

    return collected[:12]


def _classify_required_vs_preferred(text: str) -> tuple[list[str], list[str], dict[str, list[str]]]:
    """Separate skills mentioned in required vs preferred clauses."""
    required_set: set[str] = set()
    preferred_set: set[str] = set()
    mode = "required"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Handle inline preferred sections on the same line (e.g., "...Docker. Preferred: AWS, React.")
        pref_match = PREFERRED_MARKERS.search(line)
        if pref_match:
            before = line[: pref_match.start()].strip()
            after = line[pref_match.start():].strip()

            if before:
                before_skills = extract_skills_detailed(before)["skills"]
                if mode == "preferred":
                    preferred_set.update(before_skills)
                else:
                    required_set.update(before_skills)

            # Short standalone heading switches mode for subsequent lines
            if len(after.split()) <= 8 and after.endswith(":"):
                mode = "preferred"
                continue

            if not REQUIRED_MARKERS.search(after):
                preferred_set.update(extract_skills_detailed(after)["skills"])
                continue

        if REQUIRED_MARKERS.search(line) and len(line.split()) <= 8 and line.endswith(":"):
            mode = "required"
            continue

        line_skills = extract_skills_detailed(line)["skills"]
        if mode == "preferred":
            preferred_set.update(line_skills)
        else:
            required_set.update(line_skills)

    # Full-text safety pass so multi-line phrases aren't dropped
    full_info = extract_skills_detailed(text)
    all_skills = set(full_info["skills"])
    unassigned = all_skills - required_set - preferred_set
    required_set.update(unassigned)

    # If a skill appears in both required and preferred, treat it as required
    preferred_set -= required_set

    required_sorted = [s for s in full_info["skills"] if s in required_set]
    preferred_sorted = [s for s in full_info["skills"] if s in preferred_set]

    return required_sorted, preferred_sorted, full_info["categorized_display"]


def _detect_competencies(text: str) -> list[str]:
    low = text.lower()
    found: list[str] = []
    for name, cues in COMPETENCY_PATTERNS.items():
        hits = sum(1 for cue in cues if cue in low)
        if hits >= 2:
            found.append(name)
    return found


def analyze_job_description(
    job_description: str,
    job_title: str = "",
    company: str = "",
    location: str = "",
    experience_required: str = "",
) -> dict[str, Any]:
    """Extract structured skills, requirements, responsibilities, and keywords."""
    cleaned = clean_raw_text(job_description)
    if not cleaned or len(cleaned.strip()) < 15:
        raise ValueError("Job description is too short. Please provide a complete job description.")

    required_keys, preferred_keys, categorized_display = _classify_required_vs_preferred(cleaned)
    exp_req = _extract_experience_requirement(cleaned, experience_required)
    edu_req = _extract_education_requirements(cleaned)
    responsibilities = _extract_responsibilities(cleaned)
    keywords = extract_keywords(f"{job_title}\n{cleaned}", top_n=20)
    competencies = _detect_competencies(f"{job_title}\n{cleaned}")

    return {
        "job_title": job_title.strip() or "Untitled Role",
        "company": company.strip() or "Not specified",
        "location": location.strip() or "Not specified",
        "experience_input": experience_required.strip() or None,
        "job_description": cleaned,
        "required_skills": required_keys,
        "required_skills_display": [get_display_name(s) for s in required_keys],
        "preferred_skills": preferred_keys,
        "preferred_skills_display": [get_display_name(s) for s in preferred_keys],
        "all_skills": required_keys + preferred_keys,
        "categorized_skills": categorized_display,
        "experience_requirements": exp_req,
        "education_requirements": edu_req,
        "responsibilities": responsibilities,
        "keywords": keywords,
        "competencies": competencies,
        "word_count": len(cleaned.split()),
    }
