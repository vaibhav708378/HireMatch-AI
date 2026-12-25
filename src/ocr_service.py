"""Optional, lazy OCR support for image-only resume PDFs."""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
from threading import Lock
from typing import Any

logger = logging.getLogger("hirematch.ocr")

_engine: Any = None
_engine_language: str | None = None
_load_attempted = False
_load_failed = False
_lock = Lock()


def _get_engine(language: str) -> Any:
    global _engine, _engine_language, _load_attempted, _load_failed
    language = (language or "en").strip() or "en"
    if _load_attempted and _engine_language == language:
        return _engine
    with _lock:
        if _load_attempted and _engine_language == language:
            return _engine
        _load_attempted = True
        _engine_language = language
        try:
            from paddleocr import PaddleOCR  # type: ignore[import-not-found]

            try:
                _engine = PaddleOCR(lang=language, use_angle_cls=True, show_log=False)
            except (TypeError, ValueError):
                # PaddleOCR 3.x removed the 2.x angle-classifier constructor flags.
                _engine = PaddleOCR(lang=language)
            _load_failed = False
            logger.info("Loaded PaddleOCR for language '%s'.", language)
        except Exception as exc:
            _engine = None
            _load_failed = True
            logger.warning("PaddleOCR unavailable (%s).", type(exc).__name__)
    return _engine


def get_ocr_status(configured: bool, language: str) -> dict[str, Any]:
    """Describe optional OCR readiness without exposing private paths or errors."""
    installed = importlib.util.find_spec("paddleocr") is not None
    loaded = _engine is not None and _engine_language == language
    if not configured:
        state = "disabled"
    elif loaded:
        state = "ready"
    elif _load_failed and _engine_language == language:
        state = "load_failed"
    elif not installed:
        state = "dependency_missing"
    else:
        state = "configured_not_loaded"
    return {"configured": configured, "package_installed": installed, "model_loaded": loaded, "status": state, "language": language}


def extract_scanned_pdf_text(
    file_path: str | Path,
    language: str = "en",
    max_pages: int = 5,
) -> str:
    """OCR the first few pages of a PDF after normal extraction found no text."""
    engine = _get_engine(language)
    if engine is None:
        return ""
    try:
        import fitz  # PyMuPDF
        import numpy as np

        chunks: list[str] = []
        with fitz.open(str(file_path)) as document:
            for page in document[: max(1, min(int(max_pages), 20))]:
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
                    pixmap.height, pixmap.width, pixmap.n
                )
                if pixmap.n >= 3:
                    image = image[:, :, :3][:, :, ::-1].copy()
                if hasattr(engine, "ocr"):
                    try:
                        rows = engine.ocr(image, cls=True)
                    except TypeError:
                        try:
                            rows = engine.ocr(image)
                        except (AttributeError, TypeError):
                            rows = engine.predict(input=image)
                    except AttributeError:
                        rows = engine.predict(input=image)
                else:
                    rows = engine.predict(input=image)
                page_text: list[str] = []
                if rows and not isinstance(rows, list):
                    rows = list(rows)
                if rows:
                    for row in rows:
                        if not isinstance(row, dict) and hasattr(row, "json"):
                            row = row.json
                        if isinstance(row, dict) and isinstance(row.get("res"), dict):
                            row = row["res"]
                        if isinstance(row, dict):
                            page_text.extend(str(value) for value in row.get("rec_texts", []) if value)
                            continue
                        if not isinstance(row, list):
                            continue
                        for item in row:
                            if isinstance(item, (list, tuple)) and len(item) >= 2:
                                recognition = item[1]
                                if isinstance(recognition, (list, tuple)) and recognition:
                                    text = str(recognition[0]).strip()
                                    if text:
                                        page_text.append(text)
                if page_text:
                    chunks.append("\n".join(page_text))
        return "\n\n".join(chunks).strip()
    except Exception as exc:
        logger.warning("OCR extraction failed (%s).", type(exc).__name__)
        return ""
