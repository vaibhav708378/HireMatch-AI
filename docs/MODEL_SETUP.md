# AI Model Setup and Deployment

HireMatch-AI loads optional models lazily. Each feature reports its status at `GET /health`; a missing package, model, or provider leaves the baseline application usable.

## Core install

```powershell
pip install -r app/requirements.txt
```

This installs the FastAPI backend, the rule-based parser, TF-IDF matching, and MongoDB support. It does not install Sentence Transformers, spaCy, PaddleOCR, or LightGBM.

## Sentence Transformer embeddings

Install the embedding runtime and enable it in the backend environment:

```powershell
pip install -r app/requirements-embeddings.txt
```

```env
ENABLE_SENTENCE_TRANSFORMERS=true
SENTENCE_TRANSFORMER_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

The model loads once on the first match request and runs on CPU. Set `HF_HOME` to a persistent volume on a host that supports persistent storage. If the package or model is unavailable, the matcher falls back to TF-IDF and keyword overlap. The skill ontology remains a separate diagnostic and does not get counted again inside the semantic score.

## spaCy resume extraction

```powershell
pip install -r app/requirements-spacy.txt
python -m spacy download en_core_web_sm
```

Set `SPACY_MODEL=en_core_web_sm` (the default). The parser uses spaCy entities as supplemental organization, date, and location signals while retaining its current section, skill, and experience rules. Entity output is empty if spaCy or its language package is unavailable. The official spaCy model guide covers compatible model installation and production packaging: [spaCy trained pipelines](https://spacy.io/usage/models/#installing-and-using-trained-pipelines).

## Cross-Encoder recruiter reranking

The Sentence Transformers package also provides the Cross-Encoder runtime:

```env
ENABLE_CROSS_ENCODER=true
CROSS_ENCODER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2
CROSS_ENCODER_TOP_K=20
CROSS_ENCODER_BLEND_WEIGHT=0.30
```

The recruiter endpoints first score applications with the existing explainable matcher, then rerank up to 20 of its top candidates. The returned `cross_encoder_relevance_index` is a sigmoid-normalized, uncalibrated relevance index. `ranking_score` combines that index with the original match score using `CROSS_ENCODER_BLEND_WEIGHT`. Neither value is a hiring probability. If model load or inference fails, candidates retain the original match ranking.

The model loads on CPU only when recruiter ranking is requested. Its weights share the `HF_HOME` cache with Sentence Transformers. This feature is off by default.

## Gemini and OpenAI

LLM calls are centralized in `src/llm_service.py` and used by summaries, resume improvement, cover letters, and interview questions.

```env
LLM_PROVIDER=gemini
LLM_API_KEY=<backend secret>
LLM_MODEL=gemini-2.0-flash
LLM_TIMEOUT_SECONDS=15
```

For OpenAI, set `LLM_PROVIDER=openai` and optionally `LLM_MODEL=gpt-4o-mini`. Keep `LLM_API_KEY` only in the backend environment. No provider is required; factual templates and rule-based interview practice remain available. Generated text is bounded and checked for a usable response, but a person must verify every generated claim against the resume before use.

## Optional scanned-PDF OCR

Install the separate CPU dependencies only in an environment where PaddlePaddle has a compatible wheel:

```powershell
pip install -r app/requirements-ocr.txt
```

```env
ENABLE_OCR=true
OCR_LANGUAGE=en
OCR_MAX_PAGES=5
```

PyMuPDF and pypdf remain the first extraction paths. OCR runs only when both return no text. It renders no more than `OCR_MAX_PAGES` pages and returns extracted text to the normal resume parser; uploads remain behind the existing authenticated API. OCR initialization or extraction failures return the existing clear no-text error path. PaddleOCR's CPU install and `PaddleOCR.predict` API are documented in its [official quick start](https://www.paddleocr.ai/latest/en/quick_start.html). PaddleOCR and its inference models can add a substantial install and runtime footprint, so this extra is intentionally absent from the Render default.

If OCR is enabled on a persistent host, configure PaddleOCR/PaddleX model directories according to the installed major version and place them on that host's persistent disk. The model cache API changed between PaddleOCR releases, so use the official [PaddleOCR FAQ](https://www.paddleocr.ai/latest/en/FAQ.html) for the matching version. Do not enable OCR on Render until its CPU memory, disk, and cold-start behavior have been measured for the selected runtime.

## Optional LightGBM learning-to-rank

No model training or sample labels are included. The inference adapter remains disabled until a separately trained model is available:

```powershell
pip install -r app/requirements-ranking.txt
```

Required environment:

```env
ENABLE_LIGHTGBM_RANKER=true
LIGHTGBM_MODEL_PATH=/var/data/models/hirematch-ranker.txt
LIGHTGBM_MIN_VALIDATED_ROWS=200
```

The configured model path must have an adjacent file named `<model path>.metadata.json` with reviewed validation evidence:

```json
{
  "model_version": "<your model release id>",
  "validation_passed": true,
  "data_reviewed": true,
  "uses_protected_attributes": false,
  "feature_names": ["skills", "semantic", "experience", "education"],
  "validated_training_rows": 200
}
```

The row count is a minimum gate, not proof of quality. Validation should account for sample bias, leakage, role differences, and subgroup impact. Recruiter actions are not unbiased ground truth. The service never trains models or makes a hiring decision; if metadata, the model, or inference is invalid, the normal explainable score remains in use. The model output is normalized within the current candidate set and is therefore cohort-relative, not a probability.

## Health reporting

`GET /health` preserves `status`, `database_connected`, and existing fields. It also returns MongoDB status and feature status for spaCy, Sentence Transformers, Cross-Encoder, the configured LLM provider, OCR, and LightGBM. Health output includes no API keys, exception contents, or private model paths. Status values distinguish disabled, configured-but-not-loaded, ready, dependency missing, and load failure where applicable. A status of `configured_not_loaded` is intentional for lazy models.

## Deployment

The root `render.yaml` installs core requirements, Sentence Transformers, spaCy, and `en_core_web_sm`. The embedding cache uses `/var/data/huggingface`. Cross-Encoder, OCR, and LightGBM are off and are not installed by the default build. `HF_HOME` does not apply to PaddleOCR's model cache.

Vercel hosts only the React/Vite frontend. Do not put model packages, uploaded resumes, or LLM keys in frontend dependencies or `VITE_*` variables. Set `VITE_API_URL` to the Render API origin and configure all model flags and credentials on Render.

## Environment reference

| Variable | Default | Purpose |
|---|---:|---|
| `ENABLE_SENTENCE_TRANSFORMERS` | `false` (Render: `true`) | Dense semantic embeddings |
| `SENTENCE_TRANSFORMER_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model |
| `SPACY_MODEL` | `en_core_web_sm` | spaCy pipeline |
| `ENABLE_CROSS_ENCODER` | `false` | Recruiter top-20 reranking |
| `CROSS_ENCODER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Reranker model |
| `CROSS_ENCODER_TOP_K` | `20` | Number of baseline candidates reranked |
| `CROSS_ENCODER_BLEND_WEIGHT` | `0.30` | Cross-Encoder share of the combined score |
| `LLM_PROVIDER` | empty | `gemini` or `openai` |
| `LLM_API_KEY` | empty | Backend-only provider secret |
| `LLM_MODEL` | provider default | Optional provider model override |
| `LLM_TIMEOUT_SECONDS` | `15` | Bounded provider request timeout |
| `ENABLE_OCR` | `false` | OCR for text-empty PDFs |
| `OCR_LANGUAGE` | `en` | PaddleOCR language |
| `OCR_MAX_PAGES` | `5` | OCR page cap |
| `ENABLE_LIGHTGBM_RANKER` | `false` | Validated model inference gate |
| `LIGHTGBM_MODEL_PATH` | empty | Model file path; never returned by health |
| `LIGHTGBM_MIN_VALIDATED_ROWS` | `200` | Minimum sidecar-declared reviewed rows |
