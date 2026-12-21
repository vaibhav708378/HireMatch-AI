"""Pydantic schemas for HireMatch-AI REST API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

ApplicationStatus = Literal[
    "Interested",
    "Applied",
    "Assessment",
    "Interview",
    "Rejected",
    "Offer",
]
AccountRole = Literal["candidate", "recruiter"]


# ---------------------------------------------------------------------------
# Auth Schemas
# ---------------------------------------------------------------------------

class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    role: AccountRole = "candidate"

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        val = v.strip()
        if len(val) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return val

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 bytes.")
        has_letter = any(c.isalpha() for c in v)
        has_digit = any(c.isdigit() for c in v)
        if not (has_letter and has_digit):
            raise ValueError("Password must include at least one letter and one number.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=72)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def check_strength(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 bytes.")
        if not (any(c.isalpha() for c in v) and any(c.isdigit() for c in v)):
            raise ValueError("Password must include at least one letter and one number.")
        return v


# ---------------------------------------------------------------------------
# Job Analysis Schemas
# ---------------------------------------------------------------------------

class JobAnalyzeRequest(BaseModel):
    job_title: str = Field(..., min_length=2, max_length=140)
    company: str = Field(default="", max_length=140)
    location: str = Field(default="", max_length=140)
    experience_required: str = Field(default="", max_length=100)
    job_description: str = Field(..., min_length=20, max_length=30000)


# ---------------------------------------------------------------------------
# Matching Schemas
# ---------------------------------------------------------------------------

class MatchWeightsInput(BaseModel):
    skills: float = Field(default=40.0, ge=0.0, le=100.0)
    semantic: float = Field(default=30.0, ge=0.0, le=100.0)
    experience: float = Field(default=20.0, ge=0.0, le=100.0)
    education: float = Field(default=10.0, ge=0.0, le=100.0)


class MatchAnalyzeRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    job_id: str | None = None
    # Optional inline JD analysis if user doesn't pick a saved job
    job_title: str | None = Field(default=None, max_length=140)
    company: str | None = Field(default=None, max_length=140)
    location: str | None = Field(default=None, max_length=140)
    experience_required: str | None = Field(default=None, max_length=100)
    job_description: str | None = Field(default=None, max_length=30000)
    weights: MatchWeightsInput | None = None


# ---------------------------------------------------------------------------
# Resume Improvement & Summary Schemas
# ---------------------------------------------------------------------------

class ResumeImproveRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    job_id: str | None = None


class SummaryGenerateRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    job_id: str | None = None
    summary_type: Literal["general", "job_specific", "short", "detailed"] = "general"


# ---------------------------------------------------------------------------
# Application Tracker Schemas
# ---------------------------------------------------------------------------

class ApplicationCreateRequest(BaseModel):
    job_id: str | None = None
    analysis_id: str | None = None
    company: str = Field(..., min_length=1, max_length=140)
    job_title: str = Field(..., min_length=1, max_length=140)
    location: str = Field(default="", max_length=140)
    job_description: str = Field(default="", max_length=30000)
    status: ApplicationStatus = "Interested"
    application_date: str | None = None
    notes: str = Field(default="", max_length=5000)
    job_url: str = Field(default="", max_length=500)
    match_score: float | None = Field(default=None, ge=0.0, le=100.0)


class ApplicationUpdateRequest(BaseModel):
    company: str | None = Field(default=None, min_length=1, max_length=140)
    job_title: str | None = Field(default=None, min_length=1, max_length=140)
    location: str | None = Field(default=None, max_length=140)
    job_description: str | None = Field(default=None, max_length=30000)
    status: ApplicationStatus | None = None
    application_date: str | None = None
    notes: str | None = Field(default=None, max_length=5000)
    job_url: str | None = Field(default=None, max_length=500)


# ---------------------------------------------------------------------------
# Profile & Settings Schemas
# ---------------------------------------------------------------------------

class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    headline: str | None = Field(default=None, max_length=160)
    location: str | None = Field(default=None, max_length=140)
    phone: str | None = Field(default=None, max_length=30)
    linkedin_url: str | None = Field(default=None, max_length=300)
    github_url: str | None = Field(default=None, max_length=300)
    target_role: str | None = Field(default=None, max_length=140)
    bio: str | None = Field(default=None, max_length=1000)
    scoring_weights: MatchWeightsInput | None = None
    email_notifications: bool | None = None
    compact_tables: bool | None = None


class RecruiterProfileUpdateRequest(BaseModel):
    company_name: str | None = Field(default=None, min_length=2, max_length=160)
    company_website: str | None = Field(default=None, max_length=300)
    industry: str | None = Field(default=None, max_length=120)
    company_size: str | None = Field(default=None, max_length=80)
    location: str | None = Field(default=None, max_length=140)
    bio: str | None = Field(default=None, max_length=1500)


class RecruiterJobCreateRequest(BaseModel):
    job_title: str = Field(..., min_length=2, max_length=140)
    company: str = Field(..., min_length=2, max_length=160)
    location: str = Field(default="", max_length=140)
    employment_type: Literal["Full-time", "Part-time", "Contract", "Internship"] = "Full-time"
    is_remote: bool = False
    salary_range: str = Field(default="", max_length=100)
    experience_required: str = Field(default="", max_length=100)
    job_description: str = Field(..., min_length=20, max_length=30000)
    status: Literal["draft", "published"] = "published"


class RecruiterJobUpdateRequest(BaseModel):
    job_title: str | None = Field(default=None, min_length=2, max_length=140)
    company: str | None = Field(default=None, min_length=2, max_length=160)
    location: str | None = Field(default=None, max_length=140)
    employment_type: Literal["Full-time", "Part-time", "Contract", "Internship"] | None = None
    is_remote: bool | None = None
    salary_range: str | None = Field(default=None, max_length=100)
    experience_required: str | None = Field(default=None, max_length=100)
    job_description: str | None = Field(default=None, min_length=20, max_length=30000)
    status: Literal["draft", "published", "closed"] | None = None


class PublishedJobApplicationRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    cover_note: str = Field(default="", max_length=3000)


class CoverLetterRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    job_id: str | None = None
    job_title: str | None = Field(default=None, max_length=140)
    company: str | None = Field(default=None, max_length=160)
    job_description: str | None = Field(default=None, min_length=20, max_length=30000)


class InterviewGenerateRequest(BaseModel):
    role: str = Field(..., min_length=2, max_length=140)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    interview_type: Literal["technical", "hr", "project", "coding", "mixed"] = "mixed"
    resume_id: str | None = None
    job_description: str | None = Field(default=None, max_length=30000)


class InterviewAnswerRequest(BaseModel):
    question_id: str = Field(..., min_length=1, max_length=80)
    answer: str = Field(..., min_length=10, max_length=8000)
