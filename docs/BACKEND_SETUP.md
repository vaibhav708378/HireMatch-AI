# Backend Setup Guide — HireMatch-AI

## 1. Create & Activate Virtual Environment (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

*(Note: If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or call `.\.venv\Scripts\python.exe` directly.)*

## 2. Install Python Dependencies

```powershell
pip install -r app/requirements.txt
```

The base requirements keep optional model runtimes out of the default install. To enable the Sentence Transformer and spaCy integrations locally:

```powershell
pip install -r app/requirements-embeddings.txt -r app/requirements-spacy.txt
python -m spacy download en_core_web_sm
```

Other optional packages are listed in [MODEL_SETUP.md](MODEL_SETUP.md).

## 3. Configure Environment Variables

```powershell
Copy-Item app/.env.example .env
```

Set at minimum:
- `MONGODB_URI=mongodb://localhost:27017/`
- `DATABASE_NAME=hirematch_ai`
- `JWT_SECRET_KEY=<strong random string>`

Generate a secret key:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## 4. AI Integrations

- **Sentence Transformers**: Install `requirements-embeddings.txt`, then set `ENABLE_SENTENCE_TRANSFORMERS=true`. `all-MiniLM-L6-v2` loads lazily on CPU. If weights cannot download or load, matching uses the TF-IDF and keyword fallback.
- **spaCy**: Install `requirements-spacy.txt`, then run `python -m spacy download en_core_web_sm`. Entity extraction adds organization, date, and location signals; rule-based parsing remains in use if the package or model is absent.
- **Cross-Encoder**: Uses the Sentence Transformers dependency. Set `ENABLE_CROSS_ENCODER=true` to rerank the existing matcher's top 20 recruiter candidates. Its normalized relevance index is uncalibrated, not a hiring probability.
- **Gemini/OpenAI**: Set `LLM_PROVIDER=gemini` or `openai` and set the backend-only `LLM_API_KEY`. `LLM_MODEL` is optional. Requests have a bounded timeout and use factual templates if unavailable.
- **PaddleOCR**: Install `requirements-ocr.txt` only where its platform wheels are supported. Set `ENABLE_OCR=true`; OCR runs only after PDF text extraction returns no text and is capped by `OCR_MAX_PAGES`.
- **LightGBM**: Install `requirements-ranking.txt` only when a separately trained, validated model and its `.metadata.json` sidecar are available. It is disabled by default and will fall back unless the artifact passes metadata checks.
- **Password reset emails**: Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, and `FRONTEND_BASE_URL`.

The marketplace contains recruiter-created job posts only. Files under `data/sample_jobs` are development examples and are not imported as live listings.

## 5. Run Backend Server

```powershell
uvicorn app.main:app --reload
```

- Health check: `http://127.0.0.1:8000/health`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## 6. MongoDB Indexes & Security

On startup, `app/database.py` creates indexes for users, profiles, resumes, analyses, applications, published jobs, saved jobs, bulk screenings, and interview sessions. Password reset and revoked-token collections use TTL expiration indexes.

## 7. Running Backend Tests

Ensure local MongoDB is running, then run:
```powershell
pip install -r app/requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests -v
```
Tests automatically use `hirematch_ai_test` and drop it when finished.

## 8. Production Hosting

The FastAPI API is a separate Render web service described by the repository's `render.yaml`; Vercel should host only `frontend/`. The Blueprint uses a 2 GB RAM service and a 2 GB persistent disk mounted at `/var/data`. Render persistent disks require a paid service plan. The disk stores uploaded resume files at `/var/data/uploads` and the Hugging Face cache at `/var/data/huggingface`, so both survive service restarts and redeploys.

Set these backend environment variables in Render:

- `MONGODB_URI`: MongoDB Atlas or another reachable MongoDB URI.
- `JWT_SECRET_KEY`: a long, unique production secret.
- `CORS_ORIGINS`: the exact Vercel production origin, for example `https://hirematch-ai-frontend.vercel.app`. Multiple origins can be comma-separated.
- `FRONTEND_BASE_URL`: the Vercel origin, used to create password reset links.
- `ENABLE_SENTENCE_TRANSFORMERS=true` and `SENTENCE_TRANSFORMER_MODEL=sentence-transformers/all-MiniLM-L6-v2` to enable embedding similarity. Render installs its model runtime and `en_core_web_sm` through the Blueprint build command.
- `ENABLE_CROSS_ENCODER=false` by default. Enabling it loads the Cross-Encoder lazily on the first recruiter ranking request and adds its model weights to the Hugging Face cache.
- OCR and LightGBM remain disabled and are not installed in the default Render build. Enable either only after adding its optional runtime and capacity appropriate for the service.

Model weights are not stored in this repository or the Vercel deployment: model services fetch weights lazily and use `HF_HOME` for their cache. Keep backend access to the configured model source available. The first request using a model may take longer while weights download. Full environment and model details are in [MODEL_SETUP.md](MODEL_SETUP.md).
