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

For local development, leave `VITE_API_URL` unset and Vite proxies `/api` to the local FastAPI service. For Vercel, set the project environment variable `VITE_API_URL` to the public FastAPI origin, for example:

```env
VITE_API_URL=https://your-hirematch-api.onrender.com
```

Set it for Production and Preview as needed, then redeploy because Vite embeds this value at build time. Do **not** place database credentials, JWT secrets, or LLM API keys in frontend environment variables.

## 4. Deploy to Vercel

Import the repository into Vercel and set **Root Directory** to `frontend`. Keep the Vite defaults: install `npm install`, build `npm run build`, and output directory `dist`. `frontend/vercel.json` provides SPA route fallback so pages such as `/dashboard` continue to work after refresh. The frontend project uses `frontend/.vercelignore`; the repository root also has ignore rules for deployments that use the repository root.

After the FastAPI service is deployed, copy its public origin into `VITE_API_URL`. Add the exact Vercel production origin to the API's `CORS_ORIGINS` setting. The older `VITE_API_BASE_URL` name remains supported for compatibility.

## 5. Available Pages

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
| `/settings` | Scoring Weights & Server Capabilities, including optional model readiness |
| `/marketplace` | Live recruiter-posted jobs, recommendations, saves, and applications |
| `/cover-letter` | Editable factual cover letter drafts |
| `/interview-prep` | Role-specific interview practice and answer feedback |
| `/recruiter` | Recruiter dashboard and job management |
| `/recruiter/jobs` | Explainable applicant ranking, optional top-20 reranking, and bulk resume screening |

Recruiter compatibility scores are decision-support indices, never hiring probabilities. The UI shows matched and missing skills, experience evidence, and a Resume action that streams the source file only to the recruiter who owns the posting.

## 6. Testing & Production Build

```powershell
cd frontend
npm test
npm run build
npm run preview
```

Output is emitted to `frontend/dist/`.
