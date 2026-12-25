# HireMatch-AI

An explainable recruitment and career platform for candidates and recruiters. Candidates can analyze resumes, compare them with job requirements, find live recruiter postings, track applications, and practice interviews. Recruiters can publish jobs, review applicants, and screen resumes in batches.

## What works

### Candidate workspace

- Register and sign in as a candidate with bcrypt password hashing and JWT session revocation on logout.
- Upload, replace, and manage PDF, DOCX, or TXT resumes. Parsing extracts contact details, skills, experience, education, projects, and certifications.
- Analyze job descriptions and compare them with a resume using a configurable weighted score for skills, text similarity, experience, and education.
- Review matching skills, skill gaps, score contributions, and downloadable Markdown or PDF reports.
- Review a transparent ATS compatibility estimate based on document structure, contact information, extraction quality, length, and optional job skill coverage.
- Browse and save live recruiter-created openings. Recommendations are computed from a selected resume; sample files are not shown as live listings.
- Apply to a job with an owned resume and follow application status in the candidate tracker.
- Get factual resume improvement suggestions and summaries, a role-specific learning roadmap, an editable cover letter draft, and interview practice with answer feedback and performance analytics.
- View application counts and match history in the candidate dashboard.

### Recruiter workspace

- Register and sign in as a recruiter, manage company details, and view posting and application analytics.
- Create, edit, publish, and close job postings.
- Review applications to jobs owned by the recruiter. Candidate ranking uses resume text, skill coverage, experience, and education and includes an explanation.
- Bulk screen up to 20 PDF, DOCX, or TXT resumes against an owned job. Files are validated, parsed, scored, and then removed from upload storage; saved screening results are scoped to that recruiter and job.
- Update applicant statuses and export applicant details as CSV.

Recruiter rankings are decision support for human review. They do not use demographic or protected-characteristic fields and must not be used as automatic rejection rules.

## AI and scoring

- Resume text parsing uses PyMuPDF for PDFs, python-docx for Word documents, regular expressions, and spaCy when an English model is installed.
- Skill extraction uses a curated alias-aware taxonomy, contextual checks for ambiguous short tokens, and transferable skill relationships. Mentioned skills are not treated as verified proficiency.
- Matching uses scikit-learn TF-IDF cosine similarity, keyword overlap, skill relationships, experience, and education. Sentence Transformers support is included and can use sentence-transformers/all-MiniLM-L6-v2 when enabled and available.
- Sentence Transformers loads lazily on first use. If the package or model is unavailable, matching reports a local NLP fallback based on TF-IDF, keywords, and skill relationships.
- Gemini or OpenAI can be configured for resume summaries, cover letters, and interview questions. Without a configured provider, the platform uses factual templates and role-specific question generation.
- Cover letter and summary generation must be reviewed by the user. The service prompt prohibits invented qualifications, dates, achievements, and experience.
- ATS compatibility is a heuristic. It is not a score from a specific ATS vendor.

## Architecture

- Backend: FastAPI, Pydantic, PyMongo, JWT, bcrypt
- Frontend: React, Vite, React Router, Recharts, Lucide
- Database: MongoDB
- AI/NLP: spaCy, scikit-learn, Sentence Transformers, optional Gemini or OpenAI
- Resume files: local upload directory, excluded from Git

Useful backend modules:

- app/routers: authentication, resumes, matching, marketplace, recruiter, career, applications, profiles, dashboards
- app/schemas/models.py: validated request schemas
- app/database.py: MongoDB indexes and connection lifecycle
- src/resume_parser.py: PDF, DOCX, and TXT parsing
- src/skill_extractor.py: skill taxonomy and classification
- src/job_matcher.py: explainable candidate-job scoring
- src/ats_analyzer.py: heuristic ATS compatibility report
- src/career_assistant.py: factual letters and interview practice
- frontend/src/pages: candidate and recruiter pages

## Local setup

Prerequisites: Python 3.13, Node.js 18 or newer, npm, and a running MongoDB instance or Atlas database.

1. Create a Python environment and install backend packages.

       python -m venv .venv
       .\.venv\Scripts\activate
       pip install -r app/requirements.txt

   The NLP pipeline falls back to its built-in processor when a spaCy model is unavailable. Sentence Transformers and its PyTorch dependency are large downloads.

2. Copy `app/.env.example` to `.env`. Set a strong JWT_SECRET_KEY and a valid MongoDB URI. Keep `.env` local.

       Copy-Item app/.env.example .env

3. Start the backend.

       uvicorn app.main:app --reload

   API docs are available at http://127.0.0.1:8000/docs and the health endpoint is http://127.0.0.1:8000/health.

4. In another terminal, start the frontend.

       cd frontend
       npm install
       npm run dev

   Open https://hirematch-ai-lac.vercel.app/. Vite proxies /api requests to the local FastAPI server. Set VITE_API_URL in frontend/.env for a deployed or separately hosted API.

## Environment configuration

The full list is in `app/.env.example`. The primary settings are:

- MONGODB_URI and DATABASE_NAME for MongoDB
- JWT_SECRET_KEY and JWT_ACCESS_TOKEN_EXPIRE_MINUTES for authentication
- CORS_ORIGINS for permitted frontend origins
- MAX_UPLOAD_SIZE_MB for each uploaded resume
- MATCH_WEIGHT_SKILLS, MATCH_WEIGHT_SEMANTIC, MATCH_WEIGHT_EXPERIENCE, and MATCH_WEIGHT_EDUCATION for matching
- ENABLE_SENTENCE_TRANSFORMERS and SENTENCE_TRANSFORMER_MODEL for dense text embeddings
- LLM_PROVIDER, LLM_API_KEY, and LLM_MODEL for backend-only Gemini or OpenAI requests
- SMTP_HOST and related SMTP settings for password reset email
- API_RATE_LIMIT_PER_MINUTE and AUTH_RATE_LIMIT_PER_MINUTE for API limits

Use only the backend environment for database, JWT, SMTP, and LLM secrets. The in-process rate limiter is per worker; place a shared limiter at the gateway when running multiple backend workers.

## API overview

Interactive OpenAPI documentation is at /docs. A fuller route reference is in docs/API_DOCS.md.

- Authentication: /auth/register, /auth/login, /auth/me, /auth/logout, /auth/forgot-password, /auth/reset-password
- Candidate resumes and ATS: /resumes
- Job analysis and matching: /jobs and /matching
- Candidate marketplace and saved jobs: /marketplace
- Recruiter profiles, postings, candidate ranking, and bulk screening: /recruiter
- Cover letters and interview practice: /career
- Skill-gap roadmaps: /skills/roadmap/{analysis_id}
- Application tracking: /applications
- Candidate dashboard and profile: /dashboard and /profile
- Skill extraction and gaps: /skills

Registration accepts candidate or recruiter as the account role. Older accounts without a role are treated as candidates.

## Tests and build

Backend tests use an isolated MongoDB database and clean it after the suite:

    pip install -r app/requirements-dev.txt
    python -m pytest -q

Frontend tests and production build:

    cd frontend
    npm test
    npm run build

The backend integration tests skip database-dependent cases when MongoDB is unreachable. For local development in a restricted Windows environment, a writable pytest temporary directory can be supplied with the basetemp option.

## Deployment

- Frontend: create a Vercel project from this repository with Root Directory `frontend`; use the Vite build command `npm run build` and output directory `dist`. Set `VITE_API_URL` to the public backend origin in the Vercel project settings. `VITE_API_BASE_URL` remains accepted as a compatibility alias.
- Backend: deploy the FastAPI app separately using the root `render.yaml` Blueprint or another Python ASGI host. The Render start command is `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Database: use MongoDB Atlas and restrict network access to the backend host.
- Configure production `APP_ENV=production`, a strong `JWT_SECRET_KEY`, explicit `CORS_ORIGINS` containing the Vercel origin, and `FRONTEND_BASE_URL` for password reset links. `render.yaml` sets a persistent upload/model cache disk and keeps secret values in the deployment dashboard.
- Sentence Transformers remains enabled on the API service. Its weights are fetched from Hugging Face only when matching first uses embeddings and cached under `HF_HOME`; they are never bundled with Vercel's frontend.
- A Render persistent disk requires a paid web service. Without persistent storage, resume file bytes in `uploads/` are lost on restart even though MongoDB metadata remains.
- `frontend/vercel.json` supplies SPA route fallback behavior.

## Known limits

- Scanned PDFs without selectable text are rejected; OCR is not included.
- Semantic embedding support depends on the model package and cached or reachable model weights. The API uses its documented NLP fallback if unavailable.
- Password reset email delivery requires SMTP configuration.
- The default request limiter is local to a backend process and should be paired with a shared gateway limiter in multi-worker deployments.
- Resume parsing is rule-based NLP. Users and recruiters should verify extracted details and inspect source documents.
- This project provides portfolio-grade workflows and explainable decision support; production hiring use requires privacy, compliance, accessibility, and operational review appropriate to the organization.

## Deployment references

- docs/BACKEND_SETUP.md
- docs/FRONTEND_SETUP.md
- docs/API_DOCS.md

