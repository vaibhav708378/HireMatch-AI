# API Reference — HireMatch-AI

Base URL (local): `http://127.0.0.1:8000`
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

All protected routes require:
```http
Authorization: Bearer <access_token>
```

## Health
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/` | Public | Basic API info & docs link |
| GET | `/health` | Public | Backend and MongoDB status plus spaCy, embedding, Cross-Encoder, LLM, OCR, and LightGBM statuses; never returns secrets or private model paths |

## Authentication (`/auth`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | Public | Create user + profile, returns JWT |
| POST | `/auth/login` | Public | Authenticate credentials, returns JWT |
| GET | `/auth/me` | Bearer | Current authenticated user |
| POST | `/auth/logout` | Bearer | Revokes current JWT `jti` until expiration |
| POST | `/auth/forgot-password` | Public | Sends reset link if SMTP configured; reports honest status otherwise |
| POST | `/auth/reset-password` | Public | Completes password reset using valid non-expired token |

## Resumes (`/resumes`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/resumes/upload` | Bearer | Multipart file upload (`.pdf`, `.docx`, `.txt`), parse & store; optional OCR runs only for PDFs with no extracted text |
| GET | `/resumes` | Bearer | Paginated list of user's resumes |
| GET | `/resumes/{resume_id}` | Bearer | Full parsed resume + extracted text preview |
| PUT | `/resumes/{resume_id}/replace` | Bearer | Replace file, re-parse, delete old file |
| DELETE | `/resumes/{resume_id}` | Bearer | Delete record & remove file from disk |

## Job Analysis (`/jobs`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/jobs/analyze` | Bearer | Analyze pasted JD and store structured requirements |
| GET | `/jobs` | Bearer | Paginated & searchable saved jobs |
| GET | `/jobs/{job_id}` | Bearer | Single job analysis |
| DELETE | `/jobs/{job_id}` | Bearer | Delete saved job |

## Matching (`/matching`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/matching/analyze` | Bearer | Match `resume_id` vs `job_id` or inline `job_description`; include an evidence-grounded compatibility explanation |
| POST | `/matching/compare` | Candidate | Compare one resume against 2–5 job descriptions |
| GET | `/matching/history` | Bearer | Paginated past analyses |
| GET | `/matching/{analysis_id}` | Bearer | Full explainable match record |
| GET | `/matching/{analysis_id}/report` | Bearer | Download Markdown compatibility report |
| GET | `/matching/{analysis_id}/report.pdf` | Bearer | Download PDF compatibility report |
| DELETE | `/matching/{analysis_id}` | Bearer | Delete match analysis |

Matching responses include weighted score contributions, exact matched and missing skills, related skills, semantic details, and experience and education comparisons. The score is decision support and is not a hiring probability.

## Skills (`/skills`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/skills/taxonomy` | Bearer | Current skill categories & display names |
| GET | `/skills/extracted` | Bearer | Aggregated skills across user's resumes (`?resume_id=` optional) |
| GET | `/skills/gap/{analysis_id}` | Bearer | Matched, missing, transferable skills + action steps |
| GET | `/skills/roadmap/{analysis_id}` | Bearer | Three phase, evidence-based learning roadmap with optional LLM study guidance |

## Resume Improvement (`/resume`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/resume/improve` | Bearer | Quality score, missing sections, weak verbs, clarity & JD keyword tips |
| POST | `/resume/generate-summary` | Bearer | Generate `general`, `job_specific`, `short`, or `detailed` summary |

## Applications (`/applications`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/applications` | Bearer | Create private job application record |
| GET | `/applications` | Bearer | Search, filter (`?status=`), sort (`?sort_by=`), paginate + status counts |
| GET | `/applications/{application_id}` | Bearer | Single application with status history |
| PUT | `/applications/{application_id}` | Bearer | Update fields/status (appends to history) |
| DELETE | `/applications/{application_id}` | Bearer | Delete application |

## Dashboard (`/dashboard`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/dashboard/stats` | Bearer | Real MongoDB aggregations & chart series |

## Profile & Settings (`/profile`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/profile` | Bearer | Profile, default weights, server capability flags |
| PUT | `/profile` | Bearer | Update profile & normalized scoring weights |

## Job Marketplace (`/marketplace`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/marketplace/jobs` | Candidate | Search live recruiter postings; optionally rank using `resume_id` |
| GET | `/marketplace/saved` | Candidate | List saved published jobs |
| PUT | `/marketplace/jobs/{job_id}/save` | Candidate | Save a published job |
| DELETE | `/marketplace/jobs/{job_id}/save` | Candidate | Remove a saved job |
| POST | `/marketplace/jobs/{job_id}/apply` | Candidate | Apply with an owned `resume_id` |

## Recruiter Workspace (`/recruiter`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET / PUT | `/recruiter/profile` | Recruiter | Read or update the company profile |
| GET | `/recruiter/dashboard` | Recruiter | Posting, application, and status counts |
| POST / GET | `/recruiter/jobs` | Recruiter | Create and list owned job postings |
| PUT / DELETE | `/recruiter/jobs/{job_id}` | Recruiter | Update or close an owned posting |
| GET | `/recruiter/jobs/{job_id}/candidates` | Recruiter | Explainable applicant ranking; optional Cross-Encoder reranks the existing top 20 candidates |
| GET | `/recruiter/jobs/{job_id}/candidates/{application_id}/resume` | Recruiter | Stream the source resume for an application to a job owned by this recruiter |
| POST | `/recruiter/jobs/{job_id}/screen` | Recruiter | Parse and screen up to 20 PDF, DOCX, or TXT resumes, with the same optional ranking services |
| GET | `/recruiter/jobs/{job_id}/screenings` | Recruiter | Retrieve saved bulk screening results |
| PATCH | `/recruiter/applications/{application_id}/status` | Recruiter | Update status for an application to the recruiter’s own job |
| GET | `/recruiter/jobs/{job_id}/candidates.csv` | Recruiter | Export applicant details to CSV |

## Career AI (`/career`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/career/cover-letter` | Candidate | Draft a factual role-specific cover letter, with optional LLM support |
| POST | `/career/interviews` | Candidate | Create role, difficulty, and type-specific practice questions |
| POST | `/career/interviews/{session_id}/answer` | Candidate | Save an answer and receive validated LLM coaching when configured, with rubric fallback |
| GET | `/career/interviews` | Candidate | List private interview sessions |
| GET | `/career/interviews/analytics` | Candidate | View private practice score and question category analytics |

## ATS Estimate
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/resumes/ats-score` | Bearer | Explainable structure, parsing, contact, and optional job-skill estimate |

Registration accepts a role of `candidate` or `recruiter`. Existing accounts without a stored role are treated as candidates.

Recruiter ranking responses include `match_score` (the original explainable matcher score), `ranking_score` (the score used for order), `ranking_method`, factor details, and a top-level `score_label`. If Cross-Encoder is active, each reranked candidate also includes `cross_encoder_relevance_index`; it is normalized but uncalibrated. LightGBM output is cohort-normalized. Neither is a hiring probability. If an optional model is disabled or fails, the baseline matcher order is retained. Resume text used transiently for reranking is not included in the response or stored in bulk screening records.
