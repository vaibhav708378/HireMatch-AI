"""Root compatibility entry point exposing the FastAPI app.

Allows running with either:
  uvicorn app.main:app --reload   (recommended)
  uvicorn app:app --reload
"""

from app.main import app  # noqa: F401
