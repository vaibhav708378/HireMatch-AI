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
| GET | `/health` | Public | DB connectivity, spaCy status, optional feature flags |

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
| POST | `/resumes/upload` | Bearer | Multipart file upload (`.pdf`, `.docx`, `.txt`), parse & store |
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
| POST | `/matching/analyze` | Bearer | Match `resume_id` vs `job_id` or inline `job_description` |
| GET | `/matching/history` | Bearer | Paginated past analyses |
| GET | `/matching/{analysis_id}` | Bearer | Full explainable match record |
| GET | `/matching/{analysis_id}/report` | Bearer | Download Markdown compatibility report |
| DELETE | `/matching/{analysis_id}` | Bearer | Delete match analysis |

## Skills (`/skills`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/skills/taxonomy` | Bearer | Current skill categories & display names |
| GET | `/skills/extracted` | Bearer | Aggregated skills across user's resumes (`?resume_id=` optional) |
| GET | `/skills/gap/{analysis_id}` | Bearer | Matched, missing, transferable skills + action steps |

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
