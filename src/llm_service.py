"""Centralized server-side Gemini/OpenAI requests with bounded timeouts."""

from __future__ import annotations

import logging
from typing import Any, Callable

import httpx

logger = logging.getLogger("hirematch.llm")


def provider_status(provider: str, configured: bool, model: str) -> dict[str, Any]:
    normalized = (provider or "").strip().lower()
    return {
        "provider": normalized if normalized in {"gemini", "openai"} else None,
        "configured": bool(configured and normalized in {"gemini", "openai"}),
        "model_configured": bool(model),
        "status": "ready" if configured and normalized in {"gemini", "openai"} else "not_configured",
    }


def _extract_response_text(provider: str, data: dict[str, Any]) -> str:
    if provider == "gemini":
        candidates = data.get("candidates", [])
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts if isinstance(part, dict)).strip()
    choices = data.get("choices", [])
    if not choices:
        return ""
    message = choices[0].get("message", {})
    content = message.get("content", "") if isinstance(message, dict) else ""
    return content.strip() if isinstance(content, str) else ""


def generate_text(
    prompt: str,
    provider: str,
    api_key: str,
    model: str = "",
    system_prompt: str | None = None,
    max_tokens: int = 280,
    timeout_seconds: float = 15.0,
    post: Callable[..., Any] | None = None,
) -> str | None:
    """Call a configured provider and return only a bounded, non-empty text result."""
    selected = (provider or "").strip().lower()
    if not prompt.strip() or not api_key or selected not in {"gemini", "openai"}:
        return None
    request_post = post or httpx.post
    try:
        if selected == "gemini":
            chosen_model = model or "gemini-2.0-flash"
            response = request_post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{chosen_model}:generateContent",
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": f"{system_prompt or ''}\n\n{prompt}"}]}],
                    "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.3},
                },
                timeout=max(1.0, min(float(timeout_seconds), 60.0)),
            )
        else:
            chosen_model = model or "gpt-4o-mini"
            response = request_post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": chosen_model,
                    "messages": [
                        {"role": "system", "content": system_prompt or "Answer using only supplied information. If information is missing, say so or omit it."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.3,
                    "max_tokens": max_tokens,
                },
                timeout=max(1.0, min(float(timeout_seconds), 60.0)),
            )
        response.raise_for_status()
        data = response.json()
        result = _extract_response_text(selected, data if isinstance(data, dict) else {})
        # Reject empty/control-character responses and bound downstream parsing/storage.
        if not result or any(ord(char) < 9 for char in result):
            return None
        return result[: max(500, min(max_tokens * 40, 20_000))].strip()
    except Exception as exc:
        logger.warning("External LLM request failed (%s); using built-in response.", type(exc).__name__)
        return None
