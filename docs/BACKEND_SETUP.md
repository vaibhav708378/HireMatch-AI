# Backend Setup Guide — HireMatch-AI

## 1. Create & Activate Virtual Environment (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

*(Note: If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or call `.\.venv\Scripts\python.exe` directly.)*

## 2. Install Python Dependencies

```powershell
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

## 3. Configure Environment Variables

```powershell
Copy-Item .env.example .env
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

- **Sentence Transformers embeddings**: Install from `requirements.txt` and set `ENABLE_SENTENCE_TRANSFORMERS=true`. The configured model is `sentence-transformers/all-MiniLM-L6-v2` and loads lazily on the first match request. When the package or model cannot load, the API reports and uses the local TF-IDF + keyword + skill-ontology fallback.
- **External LLM summaries**: Set `LLM_PROVIDER=gemini` or `LLM_PROVIDER=openai` along with `LLM_API_KEY` (and optional `LLM_MODEL`). Kept strictly on the backend. Falls back to the factual NLP template engine if unconfigured or unreachable.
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
.\.venv\Scripts\python.exe -m pytest tests -v
```
Tests automatically use `hirematch_ai_test` and drop it when finished.
