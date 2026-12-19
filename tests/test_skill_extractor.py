"""Unit tests for NLP skill extraction, normalization, and false-positive guards."""

from __future__ import annotations

from src.skill_extractor import (
    extract_skills,
    extract_skills_detailed,
    get_all_skills,
    get_related_skills,
    normalize_skill,
    register_custom_skills,
)


def test_alias_normalization_and_deduplication():
    text = (
        "Built apps with ReactJS, React.js, NodeJS, sklearn, scikit learn, "
        "Postgres, PostgreSQL, Mongo, ML, and Amazon Web Services."
    )
    info = extract_skills_detailed(text)
    skills = info["skills"]

    assert skills.count("react") == 1
    assert "node.js" in skills
    assert "scikit-learn" in skills
    assert "postgresql" in skills
    assert "mongodb" in skills
    assert "machine learning" in skills
    assert "aws" in skills


def test_short_token_false_positive_protection():
    text = "I go to college in Pune. R&D team member working with A. C. Sharma. Vitamin C is healthy."
    skills = get_all_skills(text)
    assert "c" not in skills
    assert "r" not in skills
    assert "go" not in skills


def test_short_token_real_skill_detection():
    text = "Programming Languages: Python, C, C++, R, Go, SQL"
    skills = get_all_skills(text)
    assert "python" in skills
    assert "c" in skills
    assert "c++" in skills
    assert "r" in skills
    assert "go" in skills
    assert "sql" in skills


def test_skill_categories_and_related_graph():
    grouped = extract_skills("FastAPI, MongoDB, Docker, Pandas, AWS")
    assert "fastapi" in grouped["Web Development"]
    assert "mongodb" in grouped["Databases"]
    assert "docker" in grouped["Cloud and Tools"]
    assert "pandas" in grouped["Data Science"]

    related = get_related_skills("flask")
    assert "fastapi" in related
    assert normalize_skill("React.js") == "react"


def test_custom_skill_extensibility():
    register_custom_skills("Cloud and Tools", ["ArgoCD"], {"argo cd": "argocd"})
    assert "argocd" in get_all_skills("Deployed pipelines using Argo CD and Docker.")
