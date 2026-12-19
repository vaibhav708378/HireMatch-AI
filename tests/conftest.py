"""Shared pytest fixtures using an isolated local MongoDB test database."""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Any

import pytest
from docx import Document
from fastapi.testclient import TestClient

# Force safe test settings before importing app modules
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_NAME"] = "hirematch_ai_test"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-hirematch-ai-unit-and-api-tests-123456"
os.environ["MONGODB_URI"] = os.getenv("TEST_MONGODB_URI", "mongodb://localhost:27017/")

from app.config import get_settings  # noqa: E402
from app.database import db_manager  # noqa: E402
from app.main import app  # noqa: E402


def build_minimal_pdf(text: str) -> bytes:
    """Create a real, valid, single-page text PDF in pure Python for tests."""
    safe_lines = [
        line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        for line in text.splitlines()
        if line.strip()
    ]
    ops = ["BT", "/F1 11 Tf", "50 760 Td", "14 TL"]
    for i, line in enumerate(safe_lines[:45]):
        if i > 0:
            ops.append("T*")
        ops.append(f"({line}) Tj")
    ops.append("ET")
    stream_data = "\n".join(ops).encode("latin-1", errors="replace")

    objs: list[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("ascii") + stream_data + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return buf.getvalue()


def build_docx_bytes(lines: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    """Create a real DOCX document in memory for testing."""
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    if table_rows:
        tbl = doc.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, val in enumerate(row):
                tbl.rows[r_idx].cells[c_idx].text = val
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture(scope="session")
def test_upload_dir(tmp_path_factory) -> Path:
    return tmp_path_factory.mktemp("hirematch_uploads")


@pytest.fixture()
def client(test_upload_dir: Path, monkeypatch) -> Any:
    get_settings.cache_clear()
    settings = get_settings()
    settings.upload_dir = test_upload_dir

    uri = os.environ["MONGODB_URI"]
    db_name = "hirematch_ai_test"
    db = db_manager.reset_for_testing(uri=uri, db_name=db_name)

    if not db_manager.ping():
        pytest.skip("Local MongoDB is not reachable for integration tests.")

    # Clean slate before each test
    for col_name in db.list_collection_names():
        db[col_name].delete_many({})

    with TestClient(app) as c:
        yield c

    # Reconnect if TestClient lifespan closed the shared manager on exit
    cleanup_db = db_manager.reset_for_testing(uri=uri, db_name=db_name)
    for col_name in cleanup_db.list_collection_names():
        cleanup_db[col_name].delete_many({})
    for p in test_upload_dir.glob("*"):
        if p.is_file():
            p.unlink(missing_ok=True)


@pytest.fixture(scope="session", autouse=True)
def drop_test_db_after_session():
    yield
    try:
        client = db_manager.get_client()
        client.drop_database("hirematch_ai_test")
        db_manager.close()
    except Exception:
        pass
