# Frontend Setup Guide — HireMatch-AI

## 1. Prerequisites
- Node.js 18+ and npm 9+
- Running FastAPI backend at `http://127.0.0.1:8000`

## 2. Install & Run Development Server

```powershell
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. In development mode, Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000` so you avoid cross-origin issues.

## 3. Environment Configuration

Copy `frontend/.env.example` to `frontend/.env` only when deploying or pointing to a different backend origin:

```env
VITE_API_BASE_URL=https://your-api-domain.com
```

Do **not** place database credentials, JWT secrets, or LLM API keys in frontend environment variables.

## 4. Available Pages

| Route | Page |
|---|---|
| `/` | Landing Page |
| `/login` | Login + Forgot Password |
| `/register` | Registration |
| `/reset-password` | Password Reset (via emailed token) |
| `/dashboard` | Live Analytics Dashboard |
| `/resumes/upload` | Drag-and-Drop Resume Upload |
| `/resumes` | My Resumes List |
| `/resumes/:id` | Resume Analysis & Preview |
| `/jobs` | Job Description Analyzer |
| `/matching` | Match Results & History |
| `/compare-jobs` | Explainable comparison across multiple roles |
| `/skill-gaps` | Skill Gap Analysis and Career Roadmap |
| `/improvement` | Resume Improvement & Summary Generator |
| `/applications` | Application Tracker |
| `/profile` | User Profile |
| `/settings` | Scoring Weights & Server Capabilities |
| `/marketplace` | Live recruiter-posted jobs, recommendations, saves, and applications |
| `/cover-letter` | Editable factual cover letter drafts |
| `/interview-prep` | Role-specific interview practice and answer feedback |
| `/recruiter` | Recruiter dashboard and job management |
| `/recruiter/jobs` | Applicant ranking and bulk resume screening |

## 5. Testing & Production Build

```powershell
cd frontend
npm test
npm run build
npm run preview
```

Output is emitted to `frontend/dist/`.
