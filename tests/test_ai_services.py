"""Offline tests for optional model services and their safe fallbacks."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from src import learning_to_rank_service, ocr_service, reranking_service
from src.job_matcher import compute_semantic_similarity
from src.llm_service import generate_text
from src.resume_parser import extract_pdf_text, parse_resume_text
from src.career_assistant import evaluate_interview_answer, personalize_career_roadmap
from src.text_preprocessing import extract_resume_entities
from tests.conftest import build_minimal_pdf


def test_spacy_entity_extraction_is_optional(monkeypatch):
    entities = [
        SimpleNamespace(label_="ORG", text="Acme Labs"),
        SimpleNamespace(label_="DATE", text="2022-2024"),
        SimpleNamespace(label_="GPE", text="Pune"),
    ]
    monkeypatch.setattr("src.text_preprocessing.get_nlp", lambda: lambda text: SimpleNamespace(ents=entities))
    assert extract_resume_entities("Acme Labs, 2022-2024, Pune") == {
        "organizations": ["Acme Labs"],
        "dates": ["2022-2024"],
        "locations": ["Pune"],
    }
    monkeypatch.setattr("src.resume_parser.extract_resume_entities", lambda text: extract_resume_entities(text))
    monkeypatch.setattr("src.resume_parser.get_nlp", lambda: None)
    result = parse_resume_text("Asha Rao\nExperience\nAcme Labs 2022-2024 Pune\nPython FastAPI MongoDB")
    assert result["entities"] == {
        "organizations": ["Acme Labs"],
        "dates": ["2022-2024"],
        "locations": ["Pune"],
    }


def test_semantic_embedding_load_failure_keeps_text_fallback(monkeypatch):
    monkeypatch.setattr("src.job_matcher._try_load_sentence_transformer", lambda model_name: None)
    result = compute_semantic_similarity(
        "Python FastAPI APIs and MongoDB services",
        "Build Python FastAPI APIs with MongoDB",
        ["python", "fastapi", "mongodb"],
        ["python", "fastapi", "mongodb"],
        enable_sentence_transformers=True,
        model_name="test-model",
    )
    assert result["score"] > 0
    assert result["engine_used"] == "hybrid_tfidf_keyword"
    assert "excluded here to avoid double counting" in result["explanation"]


def test_cross_encoder_reranks_only_shortlist_and_labels_index(monkeypatch):
    class Model:
        def predict(self, pairs, **kwargs):
            assert len(pairs) == 1
            return [2.0]

    monkeypatch.setattr(reranking_service, "_get_model", lambda name: Model())
    rows, status = reranking_service.rerank_top_candidates(
        "Python API engineer",
        [{"match_score": 60, "resume_text": "Python API work"}, {"match_score": 50, "resume_text": "Other"}],
        enabled=True,
        model_name="mock-model",
        top_k=1,
        blend_weight=0.30,
    )
    assert status["applied"] is True
    assert status["reranked_count"] == 1
    assert rows[0]["cross_encoder_relevance_index"] == 88.08
    assert rows[0]["ranking_score"] > rows[0]["base_match_score"]
    assert "not a hiring probability" in rows[0]["ranking_explanation"]


def test_cross_encoder_inference_failure_preserves_baseline(monkeypatch):
    class BrokenModel:
        def predict(self, pairs, **kwargs):
            raise RuntimeError("model unavailable")

    monkeypatch.setattr(reranking_service, "_get_model", lambda name: BrokenModel())
    rows, status = reranking_service.rerank_top_candidates(
        "Python role",
        [{"match_score": 73, "resume_text": "Python"}],
        enabled=True,
        model_name="mock-model",
    )
    assert status["status"] == "inference_failed"
    assert rows[0]["ranking_score"] == 73


def test_llm_service_accepts_mocked_openai_response():
    calls = []

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": "A factual draft."}}]}

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return Response()

    result = generate_text("Prompt", "openai", "test-key", post=post)
    assert result == "A factual draft."
    assert calls[0][0].endswith("/chat/completions")
    assert calls[0][1]["timeout"] == 15.0


def test_llm_service_rejects_unconfigured_provider_without_network():
    def unexpected_post(*args, **kwargs):
        raise AssertionError("should not call provider")

    assert generate_text("Prompt", "unknown", "key", post=unexpected_post) is None


def test_interview_feedback_validates_mocked_llm_shape(monkeypatch):
    monkeypatch.setattr(
        "src.career_assistant._call_external_llm",
        lambda *args, **kwargs: '{"score": 81, "covered_topics": ["testing"], "suggestions": ["Explain one edge case."]}',
    )
    result = evaluate_interview_answer(
        "I would test normal cases and edge cases with a clear plan.",
        {"question": "How do you test?", "answer_guidance": "testing, edge cases"},
        llm_provider="openai",
        llm_api_key="mock-key",
    )
    assert result["score"] == 81
    assert result["generation_mode"] == "llm:openai"
    assert "no hiring decision" in result["method"]


def test_roadmap_llm_failure_keeps_factual_template(monkeypatch):
    monkeypatch.setattr("src.career_assistant._call_external_llm", lambda *args, **kwargs: None)
    roadmap = personalize_career_roadmap(
        {"focus_skills": ["Docker"], "phases": []},
        llm_provider="gemini",
        llm_api_key="mock-key",
    )
    assert roadmap["focus_skills"] == ["Docker"]
    assert roadmap["generation_mode"] == "evidence_template"
    assert "completed work accurately" in roadmap["personalized_guidance"]


def test_ocr_runs_only_when_text_extractors_return_empty(tmp_path: Path, monkeypatch):
    path = tmp_path / "scanned.pdf"
    path.write_bytes(build_minimal_pdf(""))
    calls = []

    def fake_ocr(file_path, language, max_pages):
        calls.append((file_path, language, max_pages))
        return "OCR extracted resume text"

    monkeypatch.setattr(ocr_service, "extract_scanned_pdf_text", fake_ocr)
    assert extract_pdf_text(path, enable_ocr=True, ocr_language="en", ocr_max_pages=3) == "OCR extracted resume text"
    assert calls and calls[0][2] == 3


def test_learning_to_rank_requires_validated_model_metadata():
    rows, status = learning_to_rank_service.apply_learning_to_ranker(
        [{"match_score": 60}], enabled=True, model_path="", minimum_validated_rows=200
    )
    assert status["applied"] is False
    assert rows[0]["match_score"] == 60
    assert learning_to_rank_service.get_ranker_status(True, "", 200)["status"] == "model_path_missing"
