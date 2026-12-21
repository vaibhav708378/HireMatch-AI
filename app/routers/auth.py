"""Authentication & authorization routes."""

from __future__ import annotations

import logging
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.config import get_settings
from app.database import get_db, parse_object_id, serialize_doc
from app.schemas.models import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.security import (
    create_access_token,
    generate_reset_token,
    get_current_user,
    hash_password,
    hash_token,
    verify_password,
)

logger = logging.getLogger("hirematch.auth")
router = APIRouter(prefix="/auth", tags=["Authentication"])


def _send_reset_email(recipient: str, reset_link: str) -> None:
    settings = get_settings()
    msg = EmailMessage()
    msg["Subject"] = "HireMatch-AI — Reset your password"
    msg["From"] = settings.smtp_from_email
    msg["To"] = recipient
    msg.set_content(
        f"You requested a password reset for your HireMatch-AI account.\n\n"
        f"Reset link (valid for 1 hour):\n{reset_link}\n\n"
        f"If you did not request this, please ignore this email."
    )
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_username and settings.smtp_password:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(msg)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    email_norm = payload.email.strip().lower()
    now = datetime.now(timezone.utc)

    if db["users"].find_one({"email": email_norm}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user_doc = {
        "full_name": payload.full_name.strip(),
        "email": email_norm,
        "role": payload.role,
        "password_hash": hash_password(payload.password),
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }

    try:
        res = db["users"].insert_one(user_doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        ) from exc

    user_id = str(res.inserted_id)

    settings = get_settings()
    if payload.role == "candidate":
        db["user_profiles"].insert_one({
            "user_id": user_id,
            "full_name": user_doc["full_name"],
            "email": email_norm,
            "headline": "",
            "location": "",
            "phone": "",
            "linkedin_url": "",
            "github_url": "",
            "target_role": "",
            "bio": "",
            "scoring_weights": settings.default_weights.as_percentages(),
            "email_notifications": False,
            "compact_tables": False,
            "created_at": now,
            "updated_at": now,
        })
        db["candidate_profiles"].insert_one({
            "user_id": user_id,
            "headline": "",
            "location": "",
            "preferred_locations": [],
            "target_role": "",
            "created_at": now,
            "updated_at": now,
        })
    else:
        db["recruiter_profiles"].insert_one({
            "user_id": user_id,
            "company_name": "",
            "company_website": "",
            "industry": "",
            "company_size": "",
            "location": "",
            "bio": "",
            "created_at": now,
            "updated_at": now,
        })

    token, _jti, expires_at = create_access_token(user_id=user_id, email=email_norm)

    return {
        "message": "Account created successfully.",
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at.isoformat(),
        "user": {
            "id": user_id,
            "full_name": user_doc["full_name"],
            "email": email_norm,
            "role": payload.role,
            "created_at": now.isoformat(),
        },
    }


@router.post("/login")
def login(payload: LoginRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    email_norm = payload.email.strip().lower()
    user = db["users"].find_one({"email": email_norm})

    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is currently disabled.",
        )

    user_id = str(user["_id"])
    token, _jti, expires_at = create_access_token(user_id=user_id, email=email_norm)

    db["users"].update_one(
        {"_id": user["_id"]},
        {"$set": {"last_login_at": datetime.now(timezone.utc)}},
    )

    return {
        "message": "Login successful.",
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at.isoformat(),
        "user": {
            "id": user_id,
            "full_name": user["full_name"],
            "email": user["email"],
            "role": user.get("role", "candidate"),
            "created_at": user.get("created_at"),
        },
    }


@router.get("/me")
def get_me(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    user = {k: v for k, v in current_user.items() if not k.startswith("_")}
    return {"user": user}


@router.post("/logout")
def logout(
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> dict[str, str]:
    jti = current_user.get("_token_jti")
    exp_ts = current_user.get("_token_exp")
    if jti:
        expires_at = (
            datetime.fromtimestamp(exp_ts, tz=timezone.utc)
            if exp_ts
            else datetime.now(timezone.utc) + timedelta(hours=24)
        )
        db["revoked_tokens"].update_one(
            {"jti": jti},
            {"$setOnInsert": {"jti": jti, "user_id": current_user["id"], "expires_at": expires_at}},
            upsert=True,
        )
    return {"message": "Logged out successfully."}


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    if not settings.email_configured:
        return {
            "email_configured": False,
            "sent": False,
            "message": (
                "Password reset email delivery is not configured on this server. "
                "Set SMTP_HOST and SMTP_FROM_EMAIL in .env to enable email resets."
            ),
        }

    email_norm = payload.email.strip().lower()
    user = db["users"].find_one({"email": email_norm})
    # Always return generic message to prevent email enumeration when SMTP is configured.
    if user:
        raw_token, token_hash = generate_reset_token()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        db["password_resets"].insert_one(
            {
                "user_id": str(user["_id"]),
                "token_hash": token_hash,
                "expires_at": expires_at,
                "used": False,
                "created_at": datetime.now(timezone.utc),
            }
        )
        reset_link = f"{settings.frontend_base_url}/reset-password?token={raw_token}"
        try:
            _send_reset_email(email_norm, reset_link)
        except Exception as exc:
            logger.error("Failed to dispatch password reset email: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to send reset email. Please verify SMTP settings.",
            ) from exc

    return {
        "email_configured": True,
        "sent": True,
        "message": "If an account exists for that email, a password reset link has been sent.",
    }


@router.post("/reset-password")
def reset_password(
    payload: ResetPasswordRequest,
    db: Database = Depends(get_db),
) -> dict[str, str]:
    token_hash = hash_token(payload.token)
    reset_doc = db["password_resets"].find_one({"token_hash": token_hash, "used": False})
    if not reset_doc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset token.",
        )

    expires_at = reset_doc.get("expires_at")
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This password reset token has expired.",
            )

    user_oid = parse_object_id(reset_doc["user_id"])
    db["users"].update_one(
        {"_id": user_oid},
        {
            "$set": {
                "password_hash": hash_password(payload.new_password),
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    db["password_resets"].update_one(
        {"_id": reset_doc["_id"]},
        {"$set": {"used": True, "used_at": datetime.now(timezone.utc)}},
    )
    return {"message": "Password has been reset successfully. You can now log in."}
