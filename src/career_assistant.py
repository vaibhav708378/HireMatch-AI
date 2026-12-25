"""Factual cover letter and interview preparation helpers."""

from __future__ import annotations

import json
import re
from typing import Any

from src.resume_improver import _call_external_llm
from src.skill_extractor import extract_skills_detailed, get_display_name
from src.text_preprocessing import extract_keywords


def _entry_text(entry: Any) -> str:
    if isinstance(entry, dict):
        return str(entry.get("raw") or entry.get("name") or "")
    return str(entry or "")


def generate_cover_letter(
    resume: dict[str, Any],
    job_title: str,
    company: str,
    job_description: str,
    llm_provider: str = "",
    llm_api_key: str = "",
    llm_model: str = "",
) -> dict[str, str]:
    """Generate a job-specific letter from resume evidence and an optional LLM."""
    facts = {
        "candidate_name": resume.get("candidate_name") or resume.get("full_name") or "",
        "resume_summary": resume.get("summary") or "",
        "skills": resume.get("technical_skills") or resume.get("skills") or [],
        "experience": [_entry_text(e) for e in (resume.get("work_experience") or [])[:4]],
        "projects": [_entry_text(p) for p in (resume.get("projects") or [])[:3]],
        "education": [_entry_text(e) for e in (resume.get("education") or [])[:2]],
    }
    prompt = (
        "Write a concise, professional cover letter using only the supplied resume facts. "
        "Do not invent employers, dates, achievements, numbers, skills, degrees, or project outcomes. "
        "If a fact is absent, omit it. Return only the letter.\n"
        f"Role: {job_title}\nCompany: {company or 'the hiring team'}\n"
        f"Job description: {job_description[:9000]}\nCandidate facts: {facts}"
    )
    generated = _call_external_llm(
        prompt,
        llm_provider,
        llm_api_key,
        llm_model,
        system_prompt="Write a concise cover letter grounded only in candidate resume facts and the supplied job description. Do not invent qualifications, experience, metrics, or projects.",
        max_tokens=650,
    ) if llm_provider and llm_api_key else None
    if generated:
        return {"letter": generated, "generation_mode": f"llm:{llm_provider}", "factuality_notice": "Review every statement against your resume before sending."}

    name = facts["candidate_name"]
    skills = [str(s) for s in facts["skills"][:6]]
    evidence = facts["experience"] or facts["projects"]
    paragraphs = [f"Dear Hiring Team,\n\nI am writing to apply for the {job_title} position at {company or 'your organization'}." ]
    if facts["resume_summary"]:
        paragraphs.append(f"My background, as described in my resume, includes {facts['resume_summary'].strip().rstrip('.') }.")
    elif skills:
        paragraphs.append(f"My resume highlights experience with {', '.join(skills)}.")
    if evidence:
        excerpt = re.sub(r"\s+", " ", evidence[0]).strip().rstrip(".")
        if excerpt:
            paragraphs.append(f"One relevant part of my background is: {excerpt}.")
    job_skills = extract_skills_detailed(job_description).get("skills", [])
    overlap = [str(s) for s in skills if any(str(s).casefold() == str(j).casefold() for j in job_skills)]
    if overlap:
        paragraphs.append(f"The role's focus on {', '.join(overlap[:5])} aligns with skills documented in my resume.")
    paragraphs.append("Thank you for considering my application. I would welcome the opportunity to discuss how my documented experience relates to this role.")
    paragraphs.append(f"Sincerely,\n{name}" if name else "Sincerely,")
    return {"letter": "\n\n".join(paragraphs), "generation_mode": "factual_template", "factuality_notice": "The draft uses only details extracted from your resume. Verify the extracted information before sending."}


def generate_interview_questions(
    role: str,
    difficulty: str,
    interview_type: str,
    resume: dict[str, Any] | None = None,
    job_description: str = "",
    llm_provider: str = "",
    llm_api_key: str = "",
    llm_model: str = "",
) -> list[dict[str, Any]]:
    """Build role-specific questions from extracted job skills and resume projects."""
    target_text = f"{role}\n{job_description}"
    skills = [get_display_name(skill) for skill in extract_skills_detailed(target_text).get("skills", [])[:8]]
    projects = (resume or {}).get("projects") or []
    project_name = _entry_text(projects[0]) if projects else "a project from your resume"
    if not project_name:
        project_name = "a project from your resume"
    if llm_provider and llm_api_key:
        prompt = (
            "Return a JSON array of 5 interview question objects. Each object must have category, question, "
            "and answer_guidance. Tailor questions to the role and requested type. Do not invent candidate "
            "experience. If resume facts are supplied, ask about those facts but do not add details. "
            "Do not include markdown fences.\n"
            f"Role: {role}\nDifficulty: {difficulty}\nQuestion type: {interview_type}\n"
            f"Extracted role skills: {skills}\nResume facts: "
            f"projects={projects[:3]}, experience={(resume or {}).get('work_experience', [])[:3]}\n"
            f"Job description: {job_description[:7000]}"
        )
        generated = _call_external_llm(
            prompt,
            llm_provider,
            llm_api_key,
            llm_model,
            system_prompt="Generate practical interview questions and concise coaching guidance. Keep all candidate-specific claims grounded in supplied resume facts.",
            max_tokens=1300,
        )
        if generated:
            try:
                payload = json.loads(generated.strip().removeprefix("```json").removesuffix("```").strip())
                if isinstance(payload, dict):
                    payload = payload.get("questions", [])
                llm_questions = [
                    {"id": f"q{index + 1}", "category": str(item.get("category", "technical")), "question": str(item["question"]).strip(), "answer_guidance": str(item["answer_guidance"]).strip()}
                    for index, item in enumerate(payload[:12])
                    if isinstance(item, dict) and item.get("question") and item.get("answer_guidance")
                ]
                if llm_questions:
                    return llm_questions
            except (json.JSONDecodeError, TypeError, KeyError):
                pass
    level_verb = {"beginner": "describe", "intermediate": "explain", "advanced": "evaluate"}.get(difficulty, "explain")
    categories = {
        "technical": ["technical"], "hr": ["hr"], "project": ["project"],
        "coding": ["coding"], "mixed": ["technical", "hr", "project", "coding"],
    }.get(interview_type, ["technical", "hr", "project", "coding"])
    questions: list[dict[str, Any]] = []
    for category in categories:
        if category == "technical":
            focus = skills[:3] or [role]
            for skill in focus:
                questions.append({"category": category, "question": f"{level_verb.capitalize()} how you would use {skill} to solve a realistic problem in a {role} role.", "answer_guidance": f"Define the problem, explain your approach to {skill}, discuss trade-offs, and describe how you would validate the result."})
        elif category == "hr":
            questions.append({"category": category, "question": "Tell me about a time you received challenging feedback and what you changed afterward.", "answer_guidance": "Use a specific situation, explain your response, and state what you learned without overstating the outcome."})
        elif category == "project":
            questions.append({"category": category, "question": f"Walk through {project_name}: what was your contribution, what decisions did you make, and what would you improve?", "answer_guidance": "Separate your own contribution from the team's work. Explain constraints, decisions, and verifiable results."})
        elif category == "coding":
            skill = skills[0] if skills else "your primary programming language"
            questions.append({"category": category, "question": f"Design a small {skill} solution for a common {role} task. State assumptions, outline the algorithm, and discuss edge cases and complexity.", "answer_guidance": "Clarify inputs and constraints, give a structured solution, test normal and edge cases, then discuss time and space complexity."})
    return [
        {"id": f"q{index + 1}", "category": item["category"], "question": item["question"], "answer_guidance": item["answer_guidance"]}
        for index, item in enumerate(questions[:12])
    ]


def get_interview_generation_mode(llm_provider: str, llm_api_key: str) -> str:
    return f"llm:{llm_provider}" if llm_provider and llm_api_key else "role and skill driven question templates"


def _parse_json_response(text: str) -> Any:
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    return json.loads(cleaned.strip())


def evaluate_interview_answer(
    answer: str,
    question: dict[str, Any],
    llm_provider: str = "",
    llm_api_key: str = "",
    llm_model: str = "",
) -> dict[str, Any]:
    """Give explainable feedback using topical coverage and answer structure."""
    words = re.findall(r"[A-Za-z][A-Za-z'-]+", answer.lower())
    guidance = question.get("answer_guidance", "")
    expected = [w for w in extract_keywords(guidance, top_n=8) if len(w) > 2]
    answer_text = f" {answer.lower()} "
    covered = [term for term in expected if f" {term.lower()} " in answer_text]
    coverage = (len(covered) / len(expected) * 100.0) if expected else 50.0
    structure = min(100.0, 20.0 + min(5, len(re.split(r"[.!?]+", answer)) - 1) * 12.0)
    length = min(100.0, len(words) / 120.0 * 100.0)
    score = round(0.6 * coverage + 0.25 * structure + 0.15 * length, 1)
    suggestions = []
    missing = [term for term in expected if term not in covered]
    if len(words) < 40:
        suggestions.append("Add a little more detail so the interviewer can follow your reasoning.")
    if missing:
        suggestions.append("Consider addressing these areas where relevant: " + ", ".join(missing[:4]) + ".")
    if not suggestions:
        suggestions.append("Your answer covers the main guidance areas. Add a concrete, verifiable example if you have one.")
    feedback = {"score": score, "covered_topics": covered, "suggestions": suggestions, "word_count": len(words), "method": "topic coverage, structure, and answer length; no hiring decision", "generation_mode": "rubric_template"}
    if not (llm_provider and llm_api_key):
        return feedback

    prompt = (
        "Return one JSON object with numeric score from 0 to 100, covered_topics as a short string array, "
        "and suggestions as a short string array. Coach only the answer's relevance, clarity, structure, and evidence. "
        "Do not claim that the candidate has experience or qualifications not stated in their answer. "
        "This is practice feedback, never a hiring decision.\n"
        f"Question: {question.get('question', '')[:1200]}\n"
        f"Answer guidance: {question.get('answer_guidance', '')[:1200]}\n"
        f"Candidate answer: {answer[:5000]}"
    )
    generated = _call_external_llm(
        prompt,
        llm_provider,
        llm_api_key,
        llm_model,
        system_prompt="Give specific, respectful interview practice coaching grounded in the supplied question and answer. Return valid JSON only.",
        max_tokens=500,
    )
    if generated:
        try:
            data = _parse_json_response(generated)
            llm_score = float(data["score"])
            llm_topics = data.get("covered_topics", [])
            llm_suggestions = data.get("suggestions", [])
            if not isinstance(llm_topics, list) or not isinstance(llm_suggestions, list) or not 0 <= llm_score <= 100:
                raise ValueError("Invalid feedback shape")
            feedback.update(
                {
                    "score": round(llm_score, 1),
                    "covered_topics": [str(item)[:100] for item in llm_topics[:8] if str(item).strip()],
                    "suggestions": [str(item)[:300] for item in llm_suggestions[:4] if str(item).strip()],
                    "method": "LLM-generated coaching from the supplied answer; no hiring decision",
                    "generation_mode": f"llm:{llm_provider}",
                }
            )
        except (json.JSONDecodeError, TypeError, ValueError, KeyError):
            pass
    return feedback


def generate_compatibility_explanation(
    match: dict[str, Any],
    job_title: str,
    llm_provider: str = "",
    llm_api_key: str = "",
    llm_model: str = "",
) -> dict[str, str]:
    """Explain existing compatibility evidence without adding candidate claims."""
    evidence = {
        "overall_score": match.get("overall_match_score"),
        "matched_skills": match.get("matched_skills", []),
        "missing_skills": match.get("missing_skills", []),
        "related_skills": match.get("related_skills", []),
        "semantic": match.get("semantic_analysis", {}).get("explanation", ""),
        "experience": match.get("experience_analysis", {}).get("explanation", ""),
        "education": match.get("education_analysis", {}).get("explanation", ""),
        "score_contributions": match.get("score_contributions", {}),
    }
    if llm_provider and llm_api_key:
        prompt = (
            f"Explain this compatibility analysis for {job_title}. Use only this evidence, clearly mention strengths and gaps, "
            "and say that the score is decision support rather than a hiring probability. Do not infer candidate traits, "
            "qualifications, or hiring outcomes. Keep the explanation under 130 words.\n"
            f"Evidence: {evidence}"
        )
        generated = _call_external_llm(
            prompt,
            llm_provider,
            llm_api_key,
            llm_model,
            system_prompt="Explain the provided structured matching evidence accurately. Do not add facts or make a hiring recommendation.",
            max_tokens=220,
        )
        if generated:
            return {"explanation": generated[:2000], "generation_mode": f"llm:{llm_provider}", "notice": "Review the source resume and evidence. This is decision support, not a hiring probability."}

    direct = ", ".join(evidence["matched_skills"][:6]) or "no exact required-skill matches were detected"
    missing = ", ".join(evidence["missing_skills"][:6]) or "no required-skill gaps were detected"
    explanation = (
        f"For {job_title}, the matcher found {direct}. Potential gaps are {missing}. "
        f"{evidence['experience']} {evidence['education']}"
    ).strip()
    return {"explanation": explanation[:2000], "generation_mode": "evidence_template", "notice": "This is decision support, not a hiring probability."}


def personalize_career_roadmap(
    roadmap: dict[str, Any],
    llm_provider: str = "",
    llm_api_key: str = "",
    llm_model: str = "",
) -> dict[str, Any]:
    """Add optional, bounded study sequencing advice to the factual roadmap."""
    result = dict(roadmap)
    result["personalized_guidance"] = (
        "Start with one required skill, build a small practical example, and only describe completed work accurately."
    )
    result["generation_mode"] = "evidence_template"
    if not (llm_provider and llm_api_key):
        return result
    prompt = (
        "Write one concise, practical study-planning paragraph based only on this existing roadmap. "
        "Do not claim the candidate has any experience, create achievements, or add skills that are not listed. "
        "Keep the recommendation focused on learning and verifiable project work.\n"
        f"Roadmap: {roadmap}"
    )
    generated = _call_external_llm(
        prompt,
        llm_provider,
        llm_api_key,
        llm_model,
        system_prompt="Personalize a learning plan using only the supplied roadmap. Do not invent candidate facts.",
        max_tokens=180,
    )
    if generated:
        result["personalized_guidance"] = generated[:1200]
        result["generation_mode"] = f"llm:{llm_provider}"
    return result
