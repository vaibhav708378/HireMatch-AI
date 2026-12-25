"""End-to-end API, MongoDB persistence, security, and user-isolation tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt

from app.config import get_settings
from tests.conftest import build_docx_bytes, build_minimal_pdf


def _register_and_token(client, email: str, name: str = "Test User", password: str = "Password123") -> tuple[str, dict]:
    resp = client.post("/auth/register", json={"full_name": name, "email": email, "password": password})
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["access_token"], data["user"]


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_openapi(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["database_connected"] is True
    assert body["database_name"] == "hirematch_ai_test"
    assert body["backend_status"] == "healthy"
    assert {"spacy_available", "status"}.issubset(body["nlp"])
    assert {"sentence_transformers", "cross_encoder", "llm", "ocr", "lightgbm_ranker"}.issubset(body["features"])
    assert "api_key" not in str(body).lower()

    spec = client.get("/openapi.json").json()
    assert "/auth/register" in spec["paths"]
    assert "/resumes/upload" in spec["paths"]
    assert "/matching/analyze" in spec["paths"]
    assert "/dashboard/stats" in spec["paths"]


def test_auth_flow_and_token_revocation(client):
    token, user = _register_and_token(client, "alice@example.com", "Alice Dev")

    # Duplicate email returns 409
    dup = client.post("/auth/register", json={"full_name": "Alice 2", "email": "alice@example.com", "password": "Password123"})
    assert dup.status_code == 409

    # Weak password returns 422
    weak = client.post("/auth/register", json={"full_name": "Weak", "email": "weak@example.com", "password": "allletters"})
    assert weak.status_code == 422

    # Bad login returns 401
    bad_login = client.post("/auth/login", json={"email": "alice@example.com", "password": "WrongPassword1"})
    assert bad_login.status_code == 401

    # Valid login
    login_res = client.post("/auth/login", json={"email": "alice@example.com", "password": "Password123"})
    assert login_res.status_code == 200
    login_token = login_res.json()["access_token"]

    # Protected /auth/me works
    me = client.get("/auth/me", headers=_auth_header(login_token))
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "alice@example.com"
    assert "password_hash" not in me.json()["user"]

    # Logout revokes JWT
    out = client.post("/auth/logout", headers=_auth_header(login_token))
    assert out.status_code == 200
    after = client.get("/auth/me", headers=_auth_header(login_token))
    assert after.status_code == 401

    # Expired JWT returns 401
    settings = get_settings()
    expired_token = jwt.encode(
        {
            "sub": user["id"],
            "email": user["email"],
            "jti": "expired-jti",
            "type": "access",
            "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    assert client.get("/auth/me", headers=_auth_header(expired_token)).status_code == 401

    # Forgot password reports honest status when SMTP not configured
    fp = client.post("/auth/forgot-password", json={"email": "alice@example.com"})
    assert fp.status_code == 200
    assert fp.json()["email_configured"] is False
    assert fp.json()["sent"] is False

    # Unused original token still valid
    assert client.get("/auth/me", headers=_auth_header(token)).status_code == 200


def test_full_resume_job_match_gap_improve_tracker_and_dashboard(client):
    token, _ = _register_and_token(client, "vaibhav.test@example.com", "Vaibhav Test")
    headers = _auth_header(token)

    # 1. Invalid uploads rejected
    assert client.post("/resumes/upload", headers=headers, files={"file": ("malware.exe", b"MZ", "application/octet-stream")}).status_code == 400
    assert client.post("/resumes/upload", headers=headers, files={"file": ("empty.txt", b"", "text/plain")}).status_code == 400
    assert client.post("/resumes/upload", headers=headers, files={"file": ("fake.pdf", b"not a real pdf", "application/pdf")}).status_code == 400

    # 2. Valid TXT, DOCX, PDF uploads
    txt_content = (
        "Vaibhav Patil\nEmail: vaibhav@example.com\nPhone: +91 9876543210\n"
        "SUMMARY\nCS student focused on Python and ML.\n"
        "SKILLS\nPython, SQL, FastAPI, MongoDB, Machine Learning, Pandas, NumPy, Git\n"
        "EDUCATION\nBachelor of Engineering in Computer Science\n"
        "PROJECTS\nI worked on an AI Resume Matcher using FastAPI.\n"
        "EXPERIENCE\nFresher\n"
    ).encode("utf-8")
    r_txt = client.post("/resumes/upload", headers=headers, files={"file": ("resume.txt", txt_content, "text/plain")})
    assert r_txt.status_code == 201
    resume_id = r_txt.json()["resume"]["id"]

    docx_bytes = build_docx_bytes(["Test Candidate", "Python, Docker, AWS, React"])
    r_docx = client.post(
        "/resumes/upload",
        headers=headers,
        files={"file": ("resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert r_docx.status_code == 201
    docx_id = r_docx.json()["resume"]["id"]

    pdf_bytes = build_minimal_pdf("Dev Kumar\nEmail: dev@example.com\nPython SQL Flask Docker")
    r_pdf = client.post("/resumes/upload", headers=headers, files={"file": ("resume.pdf", pdf_bytes, "application/pdf")})
    assert r_pdf.status_code == 201

    # Replace DOCX resume
    rep = client.put(
        f"/resumes/{docx_id}/replace",
        headers=headers,
        files={"file": ("updated.txt", b"Updated Candidate\nPython, Django, PostgreSQL, Docker, AWS", "text/plain")},
    )
    assert rep.status_code == 200
    assert "django" in rep.json()["resume"]["skills"]

    # 3. Job description analyze
    j_res = client.post(
        "/jobs/analyze",
        headers=headers,
        json={
            "job_title": "Junior Python AI Engineer",
            "company": "SampleTech",
            "location": "Pune",
            "experience_required": "0-2 years",
            "job_description": (
                "Looking for a Python developer skilled in Python, FastAPI, MongoDB, SQL, "
                "Machine Learning, Docker, and AWS. Bachelor's degree in CS. "
                "Preferred: PyTorch, React."
            ),
        },
    )
    assert j_res.status_code == 201
    job_id = j_res.json()["job"]["id"]

    # 4. Match analyze + history + report download
    m_res = client.post(
        "/matching/analyze",
        headers=headers,
        json={"resume_id": resume_id, "job_id": job_id},
    )
    assert m_res.status_code == 201
    analysis = m_res.json()["analysis"]
    analysis_id = analysis["id"]
    assert 0 < analysis["overall_match_score"] < 100
    assert analysis["compatibility_explanation"]["explanation"]
    assert "decision support" in analysis["compatibility_explanation"]["notice"].lower()
    assert "FastAPI" in analysis["matched_skills"]
    assert "Docker" in analysis["missing_skills"]
    assert "resume_text" not in analysis  # No duplicate full resume text stored

    rep_md = client.get(f"/matching/{analysis_id}/report", headers=headers)
    assert rep_md.status_code == 200
    assert "HireMatch-AI" in rep_md.text

    rep_pdf = client.get(f"/matching/{analysis_id}/report.pdf", headers=headers)
    assert rep_pdf.status_code == 200
    assert rep_pdf.headers["content-type"].startswith("application/pdf")
    assert rep_pdf.content.startswith(b"%PDF-1.4")

    # 5. Skills extracted & skill gap
    sk_res = client.get("/skills/extracted", headers=headers)
    assert sk_res.status_code == 200
    assert sk_res.json()["total_unique_skills"] >= 6

    gap_res = client.get(f"/skills/gap/{analysis_id}", headers=headers)
    assert gap_res.status_code == 200
    assert "Docker" in gap_res.json()["gap_analysis"]["missing_skills"]

    roadmap_res = client.get(f"/skills/roadmap/{analysis_id}", headers=headers)
    assert roadmap_res.status_code == 200
    assert roadmap_res.json()["roadmap"]["focus_skills"]
    assert len(roadmap_res.json()["roadmap"]["phases"]) == 3

    # 6. Resume improvement & summary generator
    imp = client.post("/resume/improve", headers=headers, json={"resume_id": resume_id, "job_id": job_id})
    assert imp.status_code == 200
    assert 0 <= imp.json()["improvement"]["quality_score"] <= 100

    summ = client.post(
        "/resume/generate-summary",
        headers=headers,
        json={"resume_id": resume_id, "job_id": job_id, "summary_type": "job_specific"},
    )
    assert summ.status_code == 200
    assert summ.json()["result"]["generation_mode"] == "nlp_template"

    # 7. Application tracker CRUD + history + search/filter
    a_create = client.post(
        "/applications",
        headers=headers,
        json={
            "job_id": job_id,
            "analysis_id": analysis_id,
            "company": "SampleTech",
            "job_title": "Junior Python AI Engineer",
            "status": "Interested",
            "notes": "Great role",
        },
    )
    assert a_create.status_code == 201
    app_id = a_create.json()["application"]["id"]

    a_upd = client.put(f"/applications/{app_id}", headers=headers, json={"status": "Applied", "notes": "Submitted online"})
    assert a_upd.status_code == 200
    assert len(a_upd.json()["application"]["history"]) == 2

    a_list = client.get("/applications?status=Applied&search=SampleTech", headers=headers)
    assert a_list.status_code == 200
    assert a_list.json()["total"] == 1
    assert a_list.json()["status_counts"]["Applied"] == 1

    # 8. Dashboard real DB statistics
    dash = client.get("/dashboard/stats", headers=headers)
    assert dash.status_code == 200
    stats = dash.json()
    assert stats["totals"]["resumes_uploaded"] == 3
    assert stats["totals"]["jobs_analyzed"] == 1
    assert stats["totals"]["analyses_completed"] == 1
    assert stats["totals"]["applications_tracked"] == 1
    assert stats["average_match_score"] == analysis["overall_match_score"]
    assert stats["best_matching_job"]["job_title"] == "Junior Python AI Engineer"

    # 9. Profile weight normalization
    prof = client.put(
        "/profile",
        headers=headers,
        json={"headline": "AI Student", "scoring_weights": {"skills": 50, "semantic": 25, "experience": 15, "education": 10}},
    )
    assert prof.status_code == 200
    assert sum(prof.json()["profile"]["scoring_weights"].values()) == 100.0

    # 10. Clean delete
    assert client.delete(f"/applications/{app_id}", headers=headers).status_code == 200
    assert client.delete(f"/resumes/{resume_id}", headers=headers).status_code == 200
    assert client.get(f"/resumes/{resume_id}", headers=headers).status_code == 404


def test_strict_user_data_isolation(client):
    tok_a, _ = _register_and_token(client, "usera@example.com", "User A")
    tok_b, _ = _register_and_token(client, "userb@example.com", "User B")

    # User A creates resume, job, analysis, application
    r_a = client.post(
        "/resumes/upload",
        headers=_auth_header(tok_a),
        files={"file": ("a.txt", b"User A\nPython FastAPI MongoDB", "text/plain")},
    ).json()["resume"]
    j_a = client.post(
        "/jobs/analyze",
        headers=_auth_header(tok_a),
        json={"job_title": "Secret Role", "company": "SecretCorp", "job_description": "Need Python FastAPI MongoDB developer."},
    ).json()["job"]
    an_a = client.post(
        "/matching/analyze",
        headers=_auth_header(tok_a),
        json={"resume_id": r_a["id"], "job_id": j_a["id"]},
    ).json()["analysis"]
    ap_a = client.post(
        "/applications",
        headers=_auth_header(tok_a),
        json={"company": "SecretCorp", "job_title": "Secret Role", "status": "Interview"},
    ).json()["application"]

    # User B must NOT read, match, or delete ANY of User A's records
    hb = _auth_header(tok_b)
    assert client.get(f"/resumes/{r_a['id']}", headers=hb).status_code == 404
    assert client.delete(f"/resumes/{r_a['id']}", headers=hb).status_code == 404
    assert client.get(f"/jobs/{j_a['id']}", headers=hb).status_code == 404
    assert client.get(f"/matching/{an_a['id']}", headers=hb).status_code == 404
    assert client.get(f"/skills/gap/{an_a['id']}", headers=hb).status_code == 404
    assert client.get(f"/applications/{ap_a['id']}", headers=hb).status_code == 404
    assert client.put(f"/applications/{ap_a['id']}", headers=hb, json={"status": "Rejected"}).status_code == 404
    assert client.delete(f"/applications/{ap_a['id']}", headers=hb).status_code == 404
    assert client.post("/matching/analyze", headers=hb, json={"resume_id": r_a["id"], "job_id": j_a["id"]}).status_code == 404

    # User B dashboard must report all zeros
    dash_b = client.get("/dashboard/stats", headers=hb).json()
    assert dash_b["totals"]["resumes_uploaded"] == 0
    assert dash_b["totals"]["jobs_analyzed"] == 0
    assert dash_b["totals"]["applications_tracked"] == 0
