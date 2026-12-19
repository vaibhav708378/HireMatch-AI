# HireMatch-AI

### AI-Powered Resume Screening, NLP Skill Extraction & Intelligent Job Matching Platform

**Analyze. Match. Grow.**

HireMatch-AI is a full-stack, explainable AI career platform that parses resumes (PDF, DOCX, TXT), extracts and normalizes technical skills using NLP, analyzes job descriptions, calculates transparent resume-job compatibility scores (0–100), identifies skill gaps with ethical upskilling recommendations, audits resume quality, generates factual professional summaries, and tracks job applications privately in MongoDB.

---

## 1. Project Introduction

Finding roles that genuinely align with a candidate's skills requires more than brittle keyword search. HireMatch-AI combines a Python/FastAPI REST backend, a spaCy and Scikit-learn NLP/ML engine, a MongoDB database, and a responsive React SaaS dashboard so candidates can inspect how every compatibility score was computed and take concrete, honest steps to improve.

## 2. Problem Statement

Job seekers and reviewers commonly face:
- Manual, time-consuming comparison between resumes and job descriptions.
- Terminology mismatches (e.g., `ReactJS` vs `React`, `Postgres` vs `PostgreSQL`, `sklearn` vs `Scikit-learn`).
- Opaque "black-box" match percentages with no explanation.
- Unclear skill gaps and generic resume tips that risk encouraging exaggerated claims.
- Scattered spreadsheets for tracking job applications and interview stages.

## 3. Project Objectives

- Parse PDF, DOCX (including tables/headers), and TXT resumes reliably without fabricating missing fields.
- Normalize, deduplicate, and categorize technical skills with alias handling and false-positive protection.
- Extract structured requirements from pasted job descriptions (required vs preferred skills, experience, education, responsibilities, keywords, competencies).
- Compute explainable 0–100 match scores using configurable, documented weights.
- Deliver honest skill gap analysis, factual resume quality suggestions, and professional summary generation.
- Provide secure JWT authentication, per-user MongoDB data isolation, and a modern SaaS UI.

## 4. Features

- **Authentication & Authorization**: Register, login, bcrypt password hashing, JWT access tokens with expiration, server-side logout revocation (`revoked_tokens` TTL collection), protected routes, profile management, and SMTP-ready forgot/reset password flow.
- **Resume Upload & Parsing**: Drag-and-drop / browse upload for `.pdf`, `.docx`, `.txt`; extension, file-size, and magic-byte validation; full text preview; replace and secure file deletion; extracts all 12 core fields (Full name, Email, Phone, Technical skills, Programming languages, Frameworks & libraries, Databases, Education, Work experience, Internships, Projects, Certifications) with absent fields labeled `Not detected`.
- **NLP Skill Extraction Engine**: Canonical display names, alias normalization, deduplication, extensible taxonomy (`register_custom_skills` / JSON file loader), false-positive guards for `C`, `R`, and `Go`, and a bidirectional related/transferable skill graph.
- **Job Description Analyzer**: Separates required vs preferred skills (including inline `Preferred:` clauses), extracts years/seniority, degree requirements, responsibilities, keywords, and role competencies.
- **Explainable Resume-Job Matching Engine**:
  - Technical skill alignment (default **40%**) with partial credit (`0.25`) for related/transferable skills.
  - Semantic similarity (default **30%**) combining TF-IDF (1–2 gram) cosine similarity, spaCy/keyword overlap, and skill-ontology proximity (plus optional `sentence-transformers` embeddings when enabled & installed).
  - Relevant experience alignment (default **20%**) — never invents missing years.
  - Education alignment (default **10%**).
  - Exportable Markdown report for every analysis.
  - Treated explicitly as **decision support**, not a guarantee of hiring suitability.
- **Skill Gap Analysis**: Categorizes **Matched**, **Missing Required**, and **Related/Transferable** skills with prioritized, ethical learning and project recommendations.
- **Resume Improvement Assistant**: Scores structure/completeness, detects missing sections, flags weak bullet phrases with action-verb replacements, checks grammar/clarity (first-person pronouns, passive voice, long lines), highlights missing JD keywords (without encouraging fabrication), and lets users keep/dismiss each suggestion.
- **Professional Summary Generator**: Produces **General**, **Job-Specific**, **Short**, and **Detailed** summaries strictly from extracted resume data. Uses a deterministic offline NLP template engine by default, or optional backend LLM (`gemini` / `openai`) when configured.
- **Application Tracker**: Private CRUD tracker with `Interested`, `Applied`, `Assessment`, `Interview`, `Rejected`, and `Offer` statuses, search, filtering, sorting, status counts, and status history timeline.
- **Live Analytics Dashboard**: Real MongoDB aggregations for resumes uploaded, jobs analyzed, average match score, best matching job, skills detected, top missing skills, match score trend bar chart, status distribution pie chart, recent analyses, and recent applications.

## 5. Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Vite, React Router, Recharts, Lucide Icons, Responsive CSS3 |
| Backend | Python 3.x, FastAPI, Uvicorn, Pydantic v2, REST API |
| Authentication | PyJWT, bcrypt, HTTP Bearer middleware, MongoDB TTL token revocation |
| Database | MongoDB (`hirematch_ai`), PyMongo |
| AI / NLP / ML | spaCy (`en_core_web_sm`), Scikit-learn (TF-IDF + Cosine Similarity), Pandas, NumPy, NLTK, optional Sentence Transformers |
| Document Parsing | pypdf (PDF), python-docx (DOCX), UTF-8/CP1252/Latin-1 decoding (TXT) |
| Testing | Pytest + FastAPI TestClient + Real MongoDB test DB, Vitest + React Testing Library |

## 6. System Architecture

```mermaid
flowchart LR
    U[User / Browser] --> FE["React + Vite Frontend (5173)"]
    FE -->|REST API + JWT| BE["FastAPI Backend (8000)"]
    BE --> AUTH["Auth & Security (bcrypt / JWT)"]
    BE --> NLP["src/ NLP & ML Engine"]
    NLP --> P1["resume_parser.py (PDF/DOCX/TXT)"]
    NLP --> P2["skill_extractor.py (Taxonomy & Ontology)"]
    NLP --> P3["job_analyzer.py"]
    NLP --> P4["job_matcher.py (TF-IDF / Semantic)"]
    NLP --> P5["skill_gap_analyzer.py & resume_improver.py"]
    BE --> DB[("MongoDB: hirematch_ai")]
    DB --> C1["users / user_profiles"]
    DB --> C2["resumes / jobs / analyses / applications"]
    DB --> C3["revoked_tokens / password_resets"]
```

## 7. Folder Structure

```text
HireMatch AI/
├── app/
│   ├── config.py              # Environment-based settings & scoring weights
│   ├── database.py            # Lazy MongoDB manager, validators, indexes
│   ├── main.py                # FastAPI entrypoint, CORS, exception handlers
│   ├── security.py            # bcrypt, JWT, path traversal & magic-byte validation
│   ├── schemas/
│   │   └── models.py          # Pydantic request schemas
│   └── routers/
│       ├── auth.py            # Register, login, me, logout, forgot/reset password
│       ├── resumes.py         # Upload, list, get, replace, delete
│       ├── jobs.py            # Analyze, list, get, delete
│       ├── matching.py        # Analyze, history, get, Markdown report, delete
│       ├── skills.py          # Taxonomy, extracted skills, skill gap report
│       ├── improvement.py     # Resume quality audit & summary generator
│       ├── applications.py    # Tracker CRUD, search/filter/sort, history
│       ├── dashboard.py       # Live MongoDB aggregations
│       └── profile.py         # User profile & scoring weight settings
├── src/                       # Reusable NLP & ML modules (legacy-compatible)
│   ├── text_preprocessing.py  # Lazy spaCy pipeline, lemmas, keywords
│   ├── skill_extractor.py     # Extensible taxonomy, aliases, ontology
│   ├── resume_parser.py       # PDF/DOCX/TXT structured parser (12 fields)
│   ├── job_analyzer.py        # JD requirement & competency extractor
│   ├── job_matcher.py         # Explainable matching engine + ST adapter
│   ├── candidate_ranker.py    # Multi-candidate ranking helper
│   ├── skill_gap_analyzer.py  # Honest gap report & upskilling steps
│   ├── resume_improver.py     # Quality audit + factual summary generator
│   └── report_generator.py    # Markdown report exporter
├── utils/
│   └── database.py            # Backwards-compatible wrapper around app.database
├── frontend/                  # React + Vite SaaS web app
│   ├── src/
│   │   ├── api/client.js      # REST client with JWT & error handling
│   │   ├── context/           # AuthContext & ToastContext
│   │   ├── components/        # AppLayout, ProtectedRoute, ScoreRing, ConfirmDialog
│   │   ├── pages/             # All 13 application pages + reset password
│   │   ├── styles/index.css   # Modern responsive SaaS design system
│   │   └── test/              # Vitest + RTL tests
│   ├── package.json
│   └── vite.config.js         # Proxies /api -> http://127.0.0.1:8000
├── data/
│   ├── sample_resumes/        # sample_resume.docx, sample_resume.txt
│   └── sample_jobs/           # Sample job descriptions for testing
├── tests/                     # Pytest suite (unit, API, MongoDB, isolation, errors)
├── docs/
│   ├── BACKEND_SETUP.md
│   ├── FRONTEND_SETUP.md
│   └── API_DOCS.md
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 8. Installation Instructions (Windows / VS Code)

### Prerequisites
- Python 3.10+ (tested on Python 3.14.2)
- Node.js 18+ & npm (tested on Node v24.18.0)
- MongoDB Community Server running locally (or a reachable MongoDB Atlas cluster)
- Git & VS Code

### Clone
```powershell
git clone https://github.com/vaibhav708378/HireMatch-AI.git
cd "HireMatch-AI"
```

## 9. Environment Configuration

Copy `.env.example` to `.env` and fill in your values. **Never commit `.env` to Git.**

```powershell
Copy-Item .env.example .env
```

Generate a strong `JWT_SECRET_KEY`:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Key environment variables:
- `MONGODB_URI` — e.g. `mongodb://localhost:27017/` or Atlas SRV URI
- `DATABASE_NAME` — `hirematch_ai`
- `JWT_SECRET_KEY` — required in production
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` — default `1440` (24h)
- `CORS_ORIGINS` — `http://localhost:5173,http://127.0.0.1:5173`
- `MAX_UPLOAD_SIZE_MB` — default `5`
- `MATCH_WEIGHT_SKILLS` / `MATCH_WEIGHT_SEMANTIC` / `MATCH_WEIGHT_EXPERIENCE` / `MATCH_WEIGHT_EDUCATION` — default `40 / 30 / 20 / 10`
- Optional: `ENABLE_SENTENCE_TRANSFORMERS`, `LLM_PROVIDER`, `LLM_API_KEY`, `SMTP_HOST`, `SMTP_FROM_EMAIL`

## 10. MongoDB Setup

Start local MongoDB (Windows Service `MongoDB` or `mongod`), or configure an active MongoDB Atlas connection string in `.env`. On API startup, `hirematch_ai` automatically initializes required indexes and JSON schema validators across:
`users`, `user_profiles`, `resumes`, `jobs`, `analyses`, `applications`, `password_resets`, `revoked_tokens`.

## 11. Backend Execution

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
uvicorn app.main:app --reload
```

Backend runs at `http://127.0.0.1:8000` with interactive Swagger UI at `http://127.0.0.1:8000/docs`.

See [docs/BACKEND_SETUP.md](docs/BACKEND_SETUP.md) for troubleshooting and details.

## 12. Frontend Execution

Open a second terminal:
```powershell
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` (automatically proxying `/api/*` requests to `http://127.0.0.1:8000`).

See [docs/FRONTEND_SETUP.md](docs/FRONTEND_SETUP.md) for production builds.

## 13. API Documentation

Full endpoint reference is in [docs/API_DOCS.md](docs/API_DOCS.md) and live OpenAPI/Swagger docs are served at `http://127.0.0.1:8000/docs`.

## 14. Testing Instructions

**Backend (Pytest — uses isolated `hirematch_ai_test` DB and drops it after the session):**
```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

**Frontend (Vitest + React Testing Library):**
```powershell
cd frontend
npm test
npm run build
```

**Legacy standalone scripts (still preserved):**
```powershell
.\.venv\Scripts\python.exe test_skill_extractor.py
.\.venv\Scripts\python.exe test_resume_parser.py
.\.venv\Scripts\python.exe test_job_matcher.py
.\.venv\Scripts\python.exe test_candidate_ranker.py
.\.venv\Scripts\python.exe test_database.py
```

## 15. Screenshots

_Add screenshots of the running application here once deployed or captured from your local browser:_
- Landing Page (`docs/screenshots/landing.png` — placeholder)
- Analytics Dashboard (`docs/screenshots/dashboard.png` — placeholder)
- Match Results & Explainable Breakdown (`docs/screenshots/matching.png` — placeholder)
- Skill Gap Analysis & Application Tracker (`docs/screenshots/tracker.png` — placeholder)

## 16. Future Improvements

- Optional OCR support (e.g., Tesseract) for scanned image-only PDFs.
- Enable dense neural embeddings (`sentence-transformers` `all-MiniLM-L6-v2`) in GPU/large-container deployments.
- Multi-resume side-by-side comparison and recruiter batch candidate ranking UI (reusing `src/candidate_ranker.py`).
- Email reminders and calendar exports for interview dates.
- Docker Compose configuration for one-command deployment.

## 17. Author Information

**Vaibhav Patil**
Computer Science Engineering Student | Aspiring Software Developer | AI & Data Science Enthusiast

- GitHub: [github.com/vaibhav708378](https://github.com/vaibhav708378)
- LinkedIn: [linkedin.com/in/vaibhav708378](https://linkedin.com/in/vaibhav708378)
- Portfolio: [vaibhavpatil70.vercel.app](https://vaibhavpatil70.vercel.app)

> **Security & Privacy Note:** Never commit `.env`, database credentials, JWT secrets, or external LLM API keys. Match scores are automated decision support — never a guarantee of hiring suitability.
