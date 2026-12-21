"""Factual Resume Improvement Assistant and Professional Summary Generator.

Provides deterministic, transparent NLP-based resume quality auditing, weak
action-verb detection, clarity/grammar checks, section completeness, and
role-specific guidance. Optionally integrates with a configured backend LLM
provider (Gemini or OpenAI) for richer phrasing while always preserving factual
resume data and falling back gracefully when unconfigured.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from src.skill_extractor import get_display_name
from src.text_preprocessing import extract_sentences

logger = logging.getLogger("hirematch.improver")

WEAK_PHRASES: dict[str, list[str]] = {
    "responsible for": ["Led", "Managed", "Owned", "Executed"],
    "worked on": ["Developed", "Built", "Engineered", "Implemented"],
    "helped with": ["Contributed to", "Collaborated on", "Supported"],
    "assisted in": ["Supported", "Collaborated on", "Facilitated"],
    "did": ["Executed", "Completed", "Delivered"],
    "made": ["Built", "Created", "Designed"],
    "used": ["Applied", "Leveraged", "Utilized"],
    "handled": ["Managed", "Coordinated", "Resolved"],
    "tried to": ["Targeted", "Explored", "Worked to improve"],
    "good at": ["Experienced with", "Skilled in", "Focused on"],
    "familiar with": ["Practiced with", "Exposure to", "Knowledge of"],
    "in charge of": ["Directed", "Oversaw", "Coordinated"],
}

FIRST_PERSON_PATTERN = re.compile(r"\b(I|me|my|myself|mine)\b")
PASSIVE_PATTERN = re.compile(r"\b(was|were|been|being)\s+\w+ed\b", re.IGNORECASE)
DOUBLE_SPACE_PATTERN = re.compile(r" {2,}")

ESSENTIAL_SECTIONS = {
    "summary": "Professional Summary / Objective",
    "skills": "Technical Skills",
    "education": "Education",
    "experience": "Work Experience",
    "projects": "Projects",
}

OPTIONAL_STRONG_SECTIONS = {
    "internships": "Internships",
    "certifications": "Certifications",
    "achievements": "Achievements / Awards",
}


def analyze_resume_improvements(
    resume_data: dict[str, Any],
    job_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Audit resume quality and return reviewable, strictly factual suggestions."""
    resume_text = resume_data.get("resume_text", "")
    sections_detected = set(resume_data.get("sections_detected", []))
    word_count = int(resume_data.get("word_count", len(resume_text.split())))
    lines = extract_sentences(resume_text)

    suggestions: list[dict[str, Any]] = []
    score = 100

    # 1. Missing essential sections
    missing_sections: list[str] = []
    for key, label in ESSENTIAL_SECTIONS.items():
        has_data = bool(resume_data.get(key)) or key in sections_detected
        if key == "experience":
            has_data = bool(resume_data.get("work_experience")) or "experience" in sections_detected
        if not has_data:
            missing_sections.append(label)
            score -= 7
            suggestions.append(
                {
                    "id": f"missing_section_{key}",
                    "category": "Structure",
                    "severity": "medium",
                    "title": f"Add a '{label}' section",
                    "original": None,
                    "suggestion": (
                        f"Consider adding a clear '{label}' heading containing your genuine "
                        + ("career goals and core strengths." if key == "summary" else f"{label.lower()} details.")
                    ),
                    "reason": "Structured section headings improve readability for both recruiters and parsers.",
                }
            )

    optional_missing = [
        label for key, label in OPTIONAL_STRONG_SECTIONS.items()
        if not resume_data.get(key) and key not in sections_detected
    ]

    # 2. Contact completeness
    if not resume_data.get("primary_email"):
        score -= 8
        suggestions.append(
            {
                "id": "missing_email",
                "category": "Contact Info",
                "severity": "high",
                "title": "Ensure a clear email address is visible",
                "original": None,
                "suggestion": "Place a professional email address near the top of your resume.",
                "reason": "Recruiters need a direct contact method.",
            }
        )
    if not resume_data.get("links"):
        score -= 3
        suggestions.append(
            {
                "id": "missing_links",
                "category": "Contact Info",
                "severity": "low",
                "title": "Consider adding GitHub or LinkedIn links",
                "original": None,
                "suggestion": "If you maintain a LinkedIn profile or GitHub portfolio, include the links in your header.",
                "reason": "Links let reviewers inspect real code and project work.",
            }
        )

    # 3. Weak bullet phrasing & action verbs
    weak_bullets: list[dict[str, Any]] = []
    for idx, line in enumerate(lines):
        if len(line.split()) < 4 or len(line) > 260:
            continue
        low = line.lower()
        for phrase, replacements in WEAK_PHRASES.items():
            if re.search(rf"\b{re.escape(phrase)}\b", low):
                suggested_line = re.sub(
                    rf"\b{re.escape(phrase)}\b",
                    replacements[0],
                    line,
                    count=1,
                    flags=re.IGNORECASE,
                )
                entry = {
                    "id": f"weak_phrase_{idx}_{phrase.replace(' ', '_')}",
                    "category": "Action Verbs",
                    "severity": "medium",
                    "title": f"Replace weak phrase '{phrase}'",
                    "original": line,
                    "suggestion": suggested_line,
                    "alternatives": replacements,
                    "reason": "Stronger action verbs clarify ownership and concrete contributions without inventing facts.",
                }
                weak_bullets.append(entry)
                suggestions.append(entry)
                score -= 2
                break
        if len(weak_bullets) >= 6:
            break

    # 4. Grammar & clarity checks (first-person pronouns, passive voice, overly long lines)
    grammar_notes: list[dict[str, Any]] = []
    fp_hits = [ln for ln in lines if FIRST_PERSON_PATTERN.search(ln) and "@" not in ln and len(ln.split()) >= 5]
    if fp_hits:
        score -= 3
        grammar_notes.append(
            {
                "id": "first_person_pronouns",
                "category": "Grammar & Style",
                "severity": "low",
                "title": "Avoid first-person pronouns ('I', 'my', 'me')",
                "original": fp_hits[0],
                "suggestion": "Start resume bullets directly with action verbs rather than 'I' or 'my'.",
                "reason": "Third-person implied style reads more concisely and professionally on resumes.",
            }
        )
        suggestions.append(grammar_notes[-1])

    passive_hits = [ln for ln in lines if PASSIVE_PATTERN.search(ln) and len(ln.split()) >= 5]
    if passive_hits:
        score -= 2
        grammar_notes.append(
            {
                "id": "passive_voice",
                "category": "Clarity",
                "severity": "low",
                "title": "Rewrite passive voice into active voice",
                "original": passive_hits[0],
                "suggestion": "Consider rewriting passive constructions (e.g., 'was built by') to active phrasing starting with the action you performed.",
                "reason": "Active phrasing highlights your actual contribution more clearly.",
            }
        )
        suggestions.append(grammar_notes[-1])

    long_lines = [ln for ln in lines if len(ln.split()) > 35]
    if long_lines:
        score -= 2
        suggestions.append(
            {
                "id": "long_bullet",
                "category": "Clarity",
                "severity": "low",
                "title": "Break long descriptions into concise bullets",
                "original": long_lines[0][:200] + ("..." if len(long_lines[0]) > 200 else ""),
                "suggestion": "Split dense sentences into concise 1–2 line bullet points focusing on what you did and the technology used.",
                "reason": "Scannable bullets improve readability during quick reviews.",
            }
        )

    if DOUBLE_SPACE_PATTERN.search(resume_text):
        suggestions.append(
            {
                "id": "formatting_spacing",
                "category": "Formatting",
                "severity": "low",
                "title": "Clean up inconsistent spacing",
                "original": None,
                "suggestion": "Check alignment and remove repeated spaces or irregular line breaks in the source document.",
                "reason": "Consistent spacing improves visual polish.",
            }
        )

    # 5. Length check
    if word_count < 120:
        score -= 8
        suggestions.append(
            {
                "id": "length_short",
                "category": "Content Depth",
                "severity": "medium",
                "title": "Resume appears quite brief",
                "original": None,
                "suggestion": (
                    f"Only {word_count} words were detected. Expand existing projects, coursework, "
                    "or responsibilities with concrete technical context you genuinely worked on."
                ),
                "reason": "Providing factual context helps match engines and reviewers understand your work.",
            }
        )
    elif word_count > 1200:
        score -= 4
        suggestions.append(
            {
                "id": "length_long",
                "category": "Content Depth",
                "severity": "low",
                "title": "Resume may be overly lengthy",
                "original": None,
                "suggestion": (
                    f"Detected {word_count} words. Consider trimming repetitive details to keep your resume focused (1–2 pages)."
                ),
                "reason": "Concise resumes emphasize the most relevant skills and projects.",
            }
        )

    # 6. Project detail check
    projects = resume_data.get("projects", [])
    if projects and all(len(p.split()) < 8 for p in projects):
        score -= 5
        suggestions.append(
            {
                "id": "project_descriptions",
                "category": "Impact & Clarity",
                "severity": "medium",
                "title": "Add concise descriptions to project entries",
                "original": projects[0],
                "suggestion": (
                    "For each project you already built, add 1–2 factual lines explaining the problem, "
                    "tools actually used, and your specific role."
                ),
                "reason": "Bare project titles do not convey scope, skills applied, or engineering contributions.",
            }
        )

    # 7. Job-specific keyword gap suggestions (never telling users to fake skills!)
    keyword_suggestions: list[dict[str, Any]] = []
    if job_data:
        req_skills = set(job_data.get("required_skills", []))
        res_skills = set(resume_data.get("skills", []))
        missing_req = sorted(req_skills - res_skills)
        if missing_req:
            display_missing = [get_display_name(s) for s in missing_req]
            keyword_suggestions.append(
                {
                    "id": "jd_missing_keywords",
                    "category": "Role Alignment",
                    "severity": "high",
                    "title": "Job description skills not found in your resume",
                    "missing_keywords": display_missing,
                    "original": None,
                    "suggestion": (
                        f"The role '{job_data.get('job_title', 'target role')}' mentions: "
                        f"{', '.join(display_missing)}. Only add a term if you have genuinely used it "
                        "in coursework, projects, or work; otherwise treat it as a learning goal."
                    ),
                    "reason": "Including accurate, verifiable terminology improves transparency and ATS parsing.",
                }
            )
            suggestions.append(keyword_suggestions[-1])

        matched_req = sorted(req_skills & res_skills)
        if matched_req:
            display_matched = [get_display_name(s) for s in matched_req]
            suggestions.append(
                {
                    "id": "jd_emphasize_matched",
                    "category": "Role Alignment",
                    "severity": "low",
                    "title": "Highlight your verified matching skills prominently",
                    "original": None,
                    "suggestion": (
                        f"Move your genuine experience with {', '.join(display_matched[:6])} "
                        "higher in your skills list or project bullets so reviewers spot them immediately."
                    ),
                    "reason": "Prioritizing relevant skills aligns presentation with the target role truthfully.",
                }
            )

    quality_score = max(0, min(100, int(score)))

    # 8. Improved summary preview using actual resume facts
    summary_preview = generate_professional_summaries(
        resume_data=resume_data,
        job_data=job_data,
        summary_type="job_specific" if job_data else "general",
    )

    return {
        "quality_score": quality_score,
        "word_count": word_count,
        "missing_sections": missing_sections,
        "optional_sections_to_consider": optional_missing,
        "weak_bullets_count": len(weak_bullets),
        "suggestions": suggestions,
        "keyword_suggestions": keyword_suggestions,
        "suggested_summary": summary_preview["summary"],
        "summary_generation_mode": summary_preview["generation_mode"],
        "factuality_notice": (
            "All suggestions preserve your factual resume data. Never invent metrics, "
            "employment history, certifications, education, or unverified skills."
        ),
    }


def _call_external_llm(
    prompt: str,
    provider: str,
    api_key: str,
    model: str,
    system_prompt: str | None = None,
    max_tokens: int = 280,
) -> str | None:
    """Optionally call Gemini or OpenAI REST API using server-side key only."""
    try:
        if provider == "gemini":
            chosen_model = model or "gemini-2.0-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{chosen_model}:generateContent"
            resp = httpx.post(
                url,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": f"{system_prompt or ''}\n\n{prompt}"}]}],
                    "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.3},
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts).strip()
                if text:
                    return text
        elif provider == "openai":
            chosen_model = model or "gpt-4o-mini"
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": chosen_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                system_prompt or (
                                    "Write concise, factual resume summaries strictly from the supplied candidate data. "
                                    "Never invent metrics, years of experience, companies, degrees, or unmentioned skills."
                                )
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.3,
                    "max_tokens": max_tokens,
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"].strip()
            if text:
                return text
    except Exception as exc:
        logger.warning("External LLM request failed (%s); falling back to NLP template engine.", type(exc).__name__)
    return None


def _build_factual_templates(
    resume_data: dict[str, Any],
    job_data: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Compose factual summaries strictly from extracted candidate data."""
    tech_skills = resume_data.get("technical_skills", []) or [
        get_display_name(s) for s in resume_data.get("skills", [])
    ]
    top_skills = tech_skills[:6]
    education = resume_data.get("education", [])
    projects = resume_data.get("projects", [])
    experience_info = resume_data.get("experience_info") or {}
    internships = resume_data.get("internships", [])
    work_exp = resume_data.get("work_experience", [])

    # Determine honest background phrase
    edu_phrase = ""
    if education:
        deg = education[0].get("degree")
        raw = education[0].get("raw", "")
        if deg:
            edu_phrase = f"candidate holding/pursuing a {deg}"
        elif raw:
            edu_phrase = f"candidate with academic background in {raw.split('|')[0].strip()[:60]}"

    years = experience_info.get("stated_years")
    if years is not None and years > 0:
        intro = f"Software professional with approximately {years} year(s) of experience"
    elif experience_info.get("is_fresher"):
        intro = "Motivated entry-level candidate"
        if edu_phrase:
            intro = f"Detail-oriented {edu_phrase}"
    elif edu_phrase:
        intro = f"Focused {edu_phrase}"
    elif work_exp:
        intro = "Results-focused candidate with documented work experience"
    else:
        intro = "Motivated technical candidate"

    skills_str = ", ".join(top_skills) if top_skills else "software development fundamentals"
    proj_names = [p.split("|")[0].strip()[:50] for p in projects[:2] if p.strip()]
    proj_clause = (
        f" Demonstrated hands-on application through projects including {', '.join(proj_names)}."
        if proj_names
        else ""
    )
    intern_clause = (
        " Includes documented internship experience."
        if internships and not (years and years > 0)
        else ""
    )

    general = f"{intro} skilled in {skills_str}.{proj_clause}{intern_clause}".strip()

    short = (
        f"{intro} focused on {', '.join(top_skills[:4]) if top_skills else 'technical problem solving'}."
    )

    detailed_parts = [
        f"{intro} with foundational experience in {skills_str}.",
    ]
    if resume_data.get("programming_languages"):
        detailed_parts.append(
            f"Programming languages listed include {', '.join(resume_data['programming_languages'][:5])}."
        )
    if resume_data.get("frameworks_and_libraries"):
        detailed_parts.append(
            f"Frameworks and libraries cited include {', '.join(resume_data['frameworks_and_libraries'][:5])}."
        )
    if resume_data.get("databases"):
        detailed_parts.append(
            f"Database technologies referenced include {', '.join(resume_data['databases'][:4])}."
        )
    if proj_names:
        detailed_parts.append(
            f"Practical work documented on the resume includes {', '.join(proj_names)}."
        )
    if internships:
        detailed_parts.append("Brings internship experience alongside academic/project work.")
    if resume_data.get("certifications"):
        detailed_parts.append(
            f"Certifications listed: {', '.join(c.split('|')[0].strip()[:45] for c in resume_data['certifications'][:2])}."
        )
    detailed = " ".join(detailed_parts)

    # Job-specific summary highlights ONLY overlapping verified skills
    if job_data:
        job_title = job_data.get("job_title") or "the target role"
        req_set = set(job_data.get("required_skills", []))
        res_set = set(resume_data.get("skills", []))
        overlap = [get_display_name(s) for s in sorted(req_set & res_set)]
        overlap_str = ", ".join(overlap[:6]) if overlap else skills_str
        job_specific = (
            f"{intro} targeting the {job_title} position, bringing verified alignment in {overlap_str}."
            f"{proj_clause}{intern_clause} Committed to contributing reliably while continuing to expand technical depth."
        )
    else:
        job_specific = general

    return {
        "general": general,
        "job_specific": job_specific,
        "short": short,
        "detailed": detailed,
    }


def generate_professional_summaries(
    resume_data: dict[str, Any],
    job_data: dict[str, Any] | None = None,
    summary_type: str = "general",
    llm_provider: str = "",
    llm_api_key: str = "",
    llm_model: str = "",
) -> dict[str, Any]:
    """Generate factual professional summaries (general, job-specific, short, detailed)."""
    valid_types = {"general", "job_specific", "short", "detailed"}
    selected_type = summary_type if summary_type in valid_types else "general"

    templates = _build_factual_templates(resume_data, job_data)
    generation_mode = "nlp_template"
    llm_used = False

    if llm_provider and llm_api_key:
        prompt = (
            f"Write a {selected_type.replace('_', ' ')} professional resume summary strictly using the facts below. "
            "Do NOT invent metrics, years of experience, companies, degrees, or unmentioned skills.\n\n"
            f"Candidate skills: {', '.join(resume_data.get('technical_skills', [])) or 'Not detected'}\n"
            f"Education: {', '.join(e.get('raw', '') for e in resume_data.get('education', [])) or 'Not detected'}\n"
            f"Projects: {', '.join(resume_data.get('projects', [])[:4]) or 'Not detected'}\n"
            f"Experience info: {resume_data.get('experience_info', {})}\n"
            f"Internships: {', '.join(resume_data.get('internships', [])[:2]) or 'None listed'}\n"
        )
        if job_data:
            prompt += (
                f"Target Job Title: {job_data.get('job_title', '')}\n"
                f"Job Required Skills: {', '.join(job_data.get('required_skills_display', []))}\n"
            )
        llm_text = _call_external_llm(prompt, llm_provider, llm_api_key, llm_model)
        if llm_text:
            templates[selected_type] = llm_text
            generation_mode = f"llm:{llm_provider}"
            llm_used = True

    return {
        "summary_type": selected_type,
        "summary": templates[selected_type],
        "variants": templates,
        "generation_mode": generation_mode,
        "llm_used": llm_used,
        "factuality_notice": (
            "Generated solely from information extracted from your uploaded resume "
            "(and matching skills from the target job description when provided). "
            "Review carefully before adding to your resume."
        ),
    }
