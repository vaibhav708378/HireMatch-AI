"""Explainable AI Resume-Job Matching Engine.

Combines:
  - Technical skill alignment (exact + alias + partial credit for related skills)
  - Lexical similarity (TF-IDF with unigrams + bigrams + cosine similarity)
  - Semantic similarity (optional Sentence Transformers model when enabled and
    installed; otherwise local hybrid NLP semantic engine using TF-IDF n-grams,
    lemmatized noun-phrase overlap, and skill-ontology proximity)
  - Experience alignment (honest comparison, never fabricating missing years)
  - Education alignment (degree rank + field match)

Preserves existing function signatures (`calculate_match_score`,
`find_missing_skills`, `calculate_skill_match`, `match_resume_to_job`).
"""

from __future__ import annotations

import logging
import re
import importlib.util
from threading import Lock
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.job_analyzer import EDUCATION_LEVEL_RULES, analyze_job_description
from src.skill_extractor import (
    get_display_name,
    get_related_skills,
    normalize_skill,
)
from src.text_preprocessing import extract_keywords, get_nlp, preprocess_text

logger = logging.getLogger("hirematch.matcher")

_st_model: Any = None
_st_load_attempted = False
_st_model_name: str | None = None
_st_lock = Lock()

DEFAULT_WEIGHTS = {
    "skills": 0.40,
    "semantic": 0.30,
    "experience": 0.20,
    "education": 0.10,
}


def _try_load_sentence_transformer(model_name: str) -> Any:
    """Optionally load Sentence Transformers lazily once if enabled & installed."""
    global _st_model, _st_load_attempted, _st_model_name
    if _st_load_attempted and _st_model_name == model_name:
        return _st_model

    with _st_lock:
        if _st_load_attempted and _st_model_name == model_name:
            return _st_model
        _st_load_attempted = True
        _st_model_name = model_name
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            _st_model = SentenceTransformer(model_name)
            logger.info("Loaded SentenceTransformer model '%s'.", model_name)
        except Exception as exc:
            logger.warning(
                "SentenceTransformers unavailable (%s). Using local hybrid NLP semantic engine.",
                type(exc).__name__,
            )
            _st_model = None
    return _st_model


def get_sentence_transformer_status(configured: bool, model_name: str) -> dict[str, Any]:
    """Report whether dense embeddings are configured, installed, and loaded."""
    package_installed = importlib.util.find_spec("sentence_transformers") is not None
    model_loaded = bool(_st_model is not None and _st_model_name == model_name)
    load_failed = bool(_st_load_attempted and _st_model_name == model_name and _st_model is None)
    if not configured:
        status = "disabled"
    elif not package_installed:
        status = "dependency_missing"
    elif model_loaded:
        status = "ready"
    elif load_failed:
        status = "model_load_failed"
    else:
        status = "configured_not_loaded"
    return {
        "configured": configured,
        "package_installed": package_installed,
        "model_loaded": model_loaded,
        "status": status,
        "model": model_name,
    }


def calculate_match_score(resume_text: str, job_description: str) -> float:
    """Compute TF-IDF (1-2 gram) cosine similarity percentage between two texts."""
    if not resume_text or not resume_text.strip() or not job_description or not job_description.strip():
        return 0.0

    proc_resume = preprocess_text(resume_text) or resume_text.lower()
    proc_job = preprocess_text(job_description) or job_description.lower()

    if not proc_resume.strip() or not proc_job.strip():
        return 0.0

    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            token_pattern=r"(?u)\b[a-zA-Z0-9][a-zA-Z0-9+#._-]*\b",
        )
        vectors = vectorizer.fit_transform([proc_resume, proc_job])
        similarity = float(cosine_similarity(vectors[0:1], vectors[1:2])[0][0])
    except ValueError:
        return 0.0

    return round(max(0.0, min(100.0, similarity * 100.0)), 2)


def _normalize_skill_list(skills: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for s in skills or []:
        norm = normalize_skill(s)
        if norm == "natural language processing":
            norm = "nlp"
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def find_missing_skills(resume_skills: list[str], required_skills: list[str]) -> list[str]:
    """Return required skills absent from resume skills (alias-normalized)."""
    resume_set = set(_normalize_skill_list(resume_skills))
    return [
        skill for skill in required_skills
        if normalize_skill(skill).replace("natural language processing", "nlp") not in resume_set
    ]


def calculate_skill_match(resume_skills: list[str], required_skills: list[str]) -> float:
    """Return percentage of required skills covered by resume skills."""
    req_norm = _normalize_skill_list(required_skills)
    if not req_norm:
        return 0.0
    res_set = set(_normalize_skill_list(resume_skills))
    matched = sum(1 for skill in req_norm if skill in res_set)
    return round((matched / len(req_norm)) * 100.0, 2)


def analyze_skill_alignment(
    resume_skills: list[str],
    required_skills: list[str],
    preferred_skills: list[str] | None = None,
) -> dict[str, Any]:
    """Classify matched, missing, and related/transferable skills."""
    res_norm = _normalize_skill_list(resume_skills)
    res_set = set(res_norm)
    req_norm = _normalize_skill_list(required_skills)
    pref_norm = _normalize_skill_list(preferred_skills or [])

    matched_req: list[str] = []
    missing_req: list[str] = []
    related_matches: list[dict[str, Any]] = []

    for req in req_norm:
        if req in res_set:
            matched_req.append(req)
        else:
            missing_req.append(req)
            related_candidates = sorted(get_related_skills(req) & res_set)
            if related_candidates:
                related_matches.append(
                    {
                        "missing_skill": get_display_name(req),
                        "missing_skill_key": req,
                        "related_candidate_skills": [get_display_name(s) for s in related_candidates],
                        "related_candidate_keys": related_candidates,
                        "note": (
                            f"Candidate lists {', '.join(get_display_name(s) for s in related_candidates)}, "
                            f"which is related to {get_display_name(req)} but not an exact match."
                        ),
                    }
                )

    matched_pref = [p for p in pref_norm if p in res_set]
    missing_pref = [p for p in pref_norm if p not in res_set]

    if not req_norm and not pref_norm:
        coverage_pct = 0.0
        weighted_skill_score = 0.0
        skill_note = "No specific technical skills were detected in the job description."
    else:
        exact_count = len(matched_req)
        # Small transparent credit (0.25) for transferable related skills, capped logically
        related_count = len(related_matches)
        base_denom = len(req_norm) if req_norm else len(pref_norm)
        coverage_pct = round((exact_count / base_denom) * 100.0, 2) if req_norm else round((len(matched_pref) / base_denom) * 100.0, 2)

        if req_norm:
            req_component = ((exact_count + 0.25 * related_count) / len(req_norm)) * 100.0
            req_component = min(100.0, req_component)
            if pref_norm:
                pref_component = (len(matched_pref) / len(pref_norm)) * 100.0
                weighted_skill_score = round((0.85 * req_component) + (0.15 * pref_component), 2)
            else:
                weighted_skill_score = round(req_component, 2)
            skill_note = (
                f"{exact_count} of {len(req_norm)} required skills matched directly"
                + (f", {related_count} supported by transferable skills (0.25 partial credit)." if related_count else ".")
            )
        else:
            weighted_skill_score = round((len(matched_pref) / len(pref_norm)) * 100.0, 2)
            skill_note = f"{len(matched_pref)} of {len(pref_norm)} preferred skills matched."

    return {
        "score": round(weighted_skill_score, 2),
        "required_skill_coverage": coverage_pct,
        "matched_skills": [get_display_name(s) for s in matched_req],
        "matched_skill_keys": matched_req,
        "missing_skills": [get_display_name(s) for s in missing_req],
        "missing_skill_keys": missing_req,
        "related_skills": related_matches,
        "matched_preferred_skills": [get_display_name(s) for s in matched_pref],
        "missing_preferred_skills": [get_display_name(s) for s in missing_pref],
        "explanation": skill_note,
    }


def compute_semantic_similarity(
    resume_text: str,
    job_description: str,
    resume_skills: list[str],
    job_skills: list[str],
    enable_sentence_transformers: bool = False,
    model_name: str = "all-MiniLM-L6-v2",
) -> dict[str, Any]:
    """Compute semantic similarity using optional Sentence Transformers or local hybrid NLP."""
    tfidf_score = calculate_match_score(resume_text, job_description)

    if not resume_text.strip() or not job_description.strip():
        return {
            "score": 0.0,
            "tfidf_cosine_similarity": 0.0,
            "engine_used": "none",
            "explanation": "Insufficient text to compute similarity.",
        }

    # Option 1: Sentence Transformers (when explicitly enabled & installed)
    if enable_sentence_transformers:
        model = _try_load_sentence_transformer(model_name)
        if model is not None:
            try:
                embeddings = model.encode([resume_text[:4000], job_description[:4000]], normalize_embeddings=True)
                cos = float(np.dot(embeddings[0], embeddings[1]))
                st_score = round(max(0.0, min(100.0, cos * 100.0)), 2)
                blended = round((0.7 * st_score) + (0.3 * tfidf_score), 2)
                return {
                    "score": blended,
                    "tfidf_cosine_similarity": tfidf_score,
                    "embedding_similarity": st_score,
                    "engine_used": f"sentence_transformers:{model_name}",
                    "explanation": (
                        f"Combined Sentence Transformer cosine similarity ({st_score}%) "
                        f"with TF-IDF lexical similarity ({tfidf_score}%)."
                    ),
                }
            except Exception as exc:
                logger.warning("SentenceTransformer inference failed: %s", type(exc).__name__)

    # Option 2: Hybrid local NLP semantic score (always works offline)
    # 1) TF-IDF n-gram cosine similarity (already computed)
    # 2) spaCy vector/noun-chunk keyword overlap
    resume_kw = set(extract_keywords(resume_text, top_n=25))
    job_kw = set(extract_keywords(job_description, top_n=25))
    kw_overlap = (len(resume_kw & job_kw) / len(job_kw) * 100.0) if job_kw else 0.0

    # 3) Skill-ontology semantic proximity (accounts for related tech stacks)
    res_set = set(_normalize_skill_list(resume_skills))
    job_set = set(_normalize_skill_list(job_skills))
    if job_set and res_set:
        prox_hits = 0.0
        for js in job_set:
            if js in res_set:
                prox_hits += 1.0
            elif get_related_skills(js) & res_set:
                prox_hits += 0.5
        ontology_score = (prox_hits / len(job_set)) * 100.0
    else:
        ontology_score = 0.0

    # 4) spaCy pipeline vector similarity if model has word vectors
    spacy_vec_score: float | None = None
    nlp = get_nlp()
    if nlp is not None and nlp.vocab.vectors_length > 0:
        d1 = nlp(resume_text[:4000])
        d2 = nlp(job_description[:4000])
        if d1.has_vector and d2.has_vector:
            spacy_vec_score = round(max(0.0, min(100.0, float(d1.similarity(d2)) * 100.0)), 2)

    if spacy_vec_score is not None:
        hybrid = (0.40 * tfidf_score) + (0.25 * kw_overlap) + (0.20 * ontology_score) + (0.15 * spacy_vec_score)
        engine = "hybrid_tfidf_spacy_ontology"
    else:
        hybrid = (0.45 * tfidf_score) + (0.25 * kw_overlap) + (0.30 * ontology_score)
        engine = "hybrid_tfidf_keyword_ontology"

    hybrid = round(max(0.0, min(100.0, hybrid)), 2)

    return {
        "score": hybrid,
        "tfidf_cosine_similarity": tfidf_score,
        "keyword_overlap_score": round(kw_overlap, 2),
        "skill_ontology_similarity": round(ontology_score, 2),
        "engine_used": engine,
        "explanation": (
            f"Local NLP semantic score combines TF-IDF n-gram cosine similarity ({tfidf_score}%), "
            f"keyword/phrase overlap ({round(kw_overlap, 1)}%), and skill-ontology proximity "
            f"({round(ontology_score, 1)}%)."
            + (
                " Sentence Transformers is not enabled; enable ENABLE_SENTENCE_TRANSFORMERS=true "
                "with sentence-transformers installed for dense neural embeddings."
                if not enable_sentence_transformers
                else ""
            )
        ),
    }


def analyze_experience_alignment(
    candidate_exp_info: dict[str, Any] | None,
    job_exp_req: dict[str, Any] | None,
    has_internships: bool = False,
    project_count: int = 0,
) -> dict[str, Any]:
    """Compare stated candidate experience honestly with job requirements."""
    cand_years = (candidate_exp_info or {}).get("stated_years")
    cand_is_fresher = bool((candidate_exp_info or {}).get("is_fresher", False))
    cand_source = (candidate_exp_info or {}).get("source", "not_detected")

    req_min = (job_exp_req or {}).get("min_years")
    req_label = (job_exp_req or {}).get("label", "Not specified")

    if req_min is None:
        if cand_years is not None:
            return {
                "score": 80.0,
                "candidate_years": cand_years,
                "required_min_years": None,
                "required_label": req_label,
                "gap_years": None,
                "status": "job_unspecified",
                "explanation": (
                    f"Job description does not specify required years of experience. "
                    f"Resume indicates approximately {cand_years} year(s) ({cand_source})."
                ),
            }
        return {
            "score": 60.0 if (has_internships or project_count > 0) else 50.0,
            "candidate_years": None,
            "required_min_years": None,
            "required_label": req_label,
            "gap_years": None,
            "status": "both_unspecified",
            "explanation": (
                "Neither the job description nor the resume clearly states years of experience. "
                + (
                    f"Found {project_count} project(s) / internship experience as practical background."
                    if (has_internships or project_count > 0)
                    else "Add clear employment or internship timelines to improve accuracy."
                )
            ),
        }

    # Job requires entry-level / fresher / 0 years
    if req_min == 0:
        bonus = 10.0 if (has_internships or project_count > 0) else 0.0
        score = min(100.0, 90.0 + bonus) if (cand_years is not None or cand_is_fresher) else 80.0
        return {
            "score": round(score, 2),
            "candidate_years": cand_years,
            "required_min_years": 0.0,
            "required_label": req_label,
            "gap_years": 0.0,
            "status": "meets_requirement",
            "explanation": (
                f"Role is open to entry-level/freshers ({req_label}). "
                + (
                    f"Practical signals detected: {project_count} project(s)"
                    + (", internship listed." if has_internships else ".")
                    if (has_internships or project_count > 0)
                    else "Adding relevant projects or internships can strengthen your profile."
                )
            ),
        }

    # Job requires >= 1 year, candidate years not detected
    if cand_years is None:
        base = 35.0 if (has_internships or project_count > 0) else 25.0
        return {
            "score": base,
            "candidate_years": None,
            "required_min_years": req_min,
            "required_label": req_label,
            "gap_years": None,
            "status": "candidate_not_detected",
            "explanation": (
                f"Job asks for {req_label}, but years of professional experience could not be detected "
                "from the resume (never inferred or fabricated). Please specify dates or total years if applicable."
            ),
        }

    gap = round(max(0.0, req_min - cand_years), 1)
    if cand_years >= req_min:
        return {
            "score": 100.0,
            "candidate_years": cand_years,
            "required_min_years": req_min,
            "required_label": req_label,
            "gap_years": 0.0,
            "status": "meets_requirement",
            "explanation": (
                f"Resume indicates ~{cand_years} year(s) of experience, meeting the stated requirement ({req_label})."
            ),
        }

    ratio = max(0.0, cand_years / req_min)
    score = round(max(15.0, min(95.0, ratio * 90.0 + (5.0 if has_internships else 0.0))), 2)
    return {
        "score": score,
        "candidate_years": cand_years,
        "required_min_years": req_min,
        "required_label": req_label,
        "gap_years": gap,
        "status": "experience_gap",
        "explanation": (
            f"Resume indicates ~{cand_years} year(s) of experience versus {req_label} requested "
            f"(gap of ~{gap} year(s)). Highlight relevant projects and internships truthfully."
        ),
    }


def _detect_candidate_degree_rank(education_entries: list[dict[str, Any]], resume_text: str) -> tuple[str | None, int]:
    combined = " ".join(e.get("raw", "") for e in education_entries) if education_entries else resume_text
    best_label = None
    best_rank = 0
    for label, pattern, rank in EDUCATION_LEVEL_RULES:
        if re.search(pattern, combined, re.IGNORECASE):
            if rank > best_rank:
                best_rank = rank
                best_label = label
    return best_label, best_rank


def analyze_education_alignment(
    education_entries: list[dict[str, Any]],
    resume_text: str,
    job_edu_req: dict[str, Any] | None,
) -> dict[str, Any]:
    """Compare candidate education level and field honestly with job requirements."""
    cand_degree, cand_rank = _detect_candidate_degree_rank(education_entries, resume_text)
    req_degree = (job_edu_req or {}).get("required_degree")
    req_rank = int((job_edu_req or {}).get("degree_rank", 0) or 0)
    req_fields = (job_edu_req or {}).get("fields", [])

    edu_text = " ".join(e.get("raw", "") for e in education_entries).lower() or resume_text.lower()
    field_hit = any(f.lower().split(" / ")[0] in edu_text for f in req_fields) if req_fields else False

    if req_rank == 0:
        score = 85.0 if cand_rank > 0 else 65.0
        return {
            "score": score,
            "candidate_degree": cand_degree or "Not detected",
            "required_degree": "Not specified",
            "status": "job_unspecified",
            "explanation": (
                "Job description does not specify a mandatory degree requirement. "
                + (
                    f"Detected candidate education: {cand_degree}."
                    if cand_degree
                    else "No formal degree was detected in the resume."
                )
            ),
        }

    if cand_rank == 0:
        return {
            "score": 20.0,
            "candidate_degree": "Not detected",
            "required_degree": req_degree,
            "status": "candidate_not_detected",
            "explanation": (
                f"Job mentions {req_degree}, but no education/degree information was detected in the resume."
            ),
        }

    if cand_rank >= req_rank:
        score = 100.0 if (not req_fields or field_hit) else 88.0
        return {
            "score": score,
            "candidate_degree": cand_degree,
            "required_degree": req_degree,
            "status": "meets_requirement",
            "explanation": (
                f"Detected {cand_degree}, which meets the stated {req_degree} requirement"
                + (" in a relevant field." if field_hit else ".")
            ),
        }

    score = round(max(30.0, (cand_rank / req_rank) * 75.0), 2)
    return {
        "score": score,
        "candidate_degree": cand_degree,
        "required_degree": req_degree,
        "status": "below_preferred_level",
        "explanation": (
            f"Detected {cand_degree}, which is below the stated {req_degree}. "
            "Practical experience, projects, or certifications may still be relevant."
        ),
    }


def _normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    raw = dict(DEFAULT_WEIGHTS)
    if weights:
        for key in DEFAULT_WEIGHTS:
            if key in weights and weights[key] is not None:
                raw[key] = max(0.0, float(weights[key]))
    total = sum(raw.values())
    if total <= 0:
        return dict(DEFAULT_WEIGHTS)
    return {k: v / total for k, v in raw.items()}


def compute_detailed_match(
    resume_data: dict[str, Any],
    job_data: dict[str, Any],
    weights: dict[str, float] | None = None,
    enable_sentence_transformers: bool = False,
    sentence_transformer_model: str = "all-MiniLM-L6-v2",
) -> dict[str, Any]:
    """Compute a transparent, explainable 0-100 compatibility assessment."""
    resume_text = resume_data.get("resume_text", "")
    resume_skills = resume_data.get("skills", [])
    job_description = job_data.get("job_description", "")

    # Ensure job requirements are populated if raw job_description passed
    if "required_skills" not in job_data and job_description:
        job_data = analyze_job_description(
            job_description=job_description,
            job_title=job_data.get("job_title", ""),
            company=job_data.get("company", ""),
            location=job_data.get("location", ""),
            experience_required=job_data.get("experience_input") or "",
        )

    required_skills = job_data.get("required_skills", [])
    preferred_skills = job_data.get("preferred_skills", [])
    all_job_skills = list(dict.fromkeys(required_skills + preferred_skills))

    skill_result = analyze_skill_alignment(resume_skills, required_skills, preferred_skills)
    semantic_result = compute_semantic_similarity(
        resume_text=resume_text,
        job_description=job_description,
        resume_skills=resume_skills,
        job_skills=all_job_skills,
        enable_sentence_transformers=enable_sentence_transformers,
        model_name=sentence_transformer_model,
    )
    experience_result = analyze_experience_alignment(
        candidate_exp_info=resume_data.get("experience_info"),
        job_exp_req=job_data.get("experience_requirements"),
        has_internships=bool(resume_data.get("internships")),
        project_count=len(resume_data.get("projects", [])),
    )
    education_result = analyze_education_alignment(
        education_entries=resume_data.get("education", []),
        resume_text=resume_text,
        job_edu_req=job_data.get("education_requirements"),
    )

    norm_w = _normalize_weights(weights)
    contributions = {
        "skills": round(skill_result["score"] * norm_w["skills"], 2),
        "semantic": round(semantic_result["score"] * norm_w["semantic"], 2),
        "experience": round(experience_result["score"] * norm_w["experience"], 2),
        "education": round(education_result["score"] * norm_w["education"], 2),
    }
    overall_score = round(max(0.0, min(100.0, sum(contributions.values()))), 2)

    weights_pct = {k: round(v * 100.0, 2) for k, v in norm_w.items()}
    formula_text = (
        f"({skill_result['score']} × {weights_pct['skills']}%) + "
        f"({semantic_result['score']} × {weights_pct['semantic']}%) + "
        f"({experience_result['score']} × {weights_pct['experience']}%) + "
        f"({education_result['score']} × {weights_pct['education']}%) = {overall_score}%"
    )

    if overall_score >= 80:
        band = "Strong Alignment"
    elif overall_score >= 60:
        band = "Good Alignment"
    elif overall_score >= 40:
        band = "Moderate Alignment"
    else:
        band = "Low Alignment"

    return {
        "overall_match_score": overall_score,
        "alignment_band": band,
        "skill_match_percentage": skill_result["required_skill_coverage"],
        "skill_alignment_score": skill_result["score"],
        "semantic_similarity_score": semantic_result["score"],
        "text_similarity_score": semantic_result["tfidf_cosine_similarity"],
        "experience_alignment_score": experience_result["score"],
        "education_alignment_score": education_result["score"],
        "matched_skills": skill_result["matched_skills"],
        "missing_skills": skill_result["missing_skills"],
        "related_skills": skill_result["related_skills"],
        "matched_preferred_skills": skill_result["matched_preferred_skills"],
        "missing_preferred_skills": skill_result["missing_preferred_skills"],
        "skill_analysis": skill_result,
        "semantic_analysis": semantic_result,
        "experience_analysis": experience_result,
        "education_analysis": education_result,
        "weights_used": weights_pct,
        "score_contributions": contributions,
        "calculation_formula": formula_text,
        "disclaimer": (
            "This score is automated decision support computed from extracted text, skills, "
            "and configurable weights. It is not a guarantee of hiring suitability or a fully "
            "objective assessment of candidate ability."
        ),
    }


def match_resume_to_job(
    resume_text: str,
    job_description: str,
    resume_skills: list[str],
    required_skills: list[str],
) -> dict[str, Any]:
    """Backwards-compatible match helper used by legacy tests and candidate_ranker."""
    text_score = calculate_match_score(resume_text, job_description)
    missing_skills = find_missing_skills(resume_skills, required_skills)
    skill_score = calculate_skill_match(resume_skills, required_skills)

    return {
        "text_similarity_score": text_score,
        "skill_match_percentage": skill_score,
        "missing_skills": missing_skills,
    }
