import io

import docx
import fitz
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services.chunking_service import chunk_pages
from app.services.document_service import process_uploaded_document

client = TestClient(app)


def _make_pdf_bytes(text: str = "Company leave policy allows 20 days per year.") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx_bytes(text: str = "Payment terms are net 30 days.") -> bytes:
    d = docx.Document()
    d.add_paragraph(text)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def test_upload_valid_pdf_and_docx(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.document_service.APP_DB_PATH", tmp_path / "app.db")
    monkeypatch.setattr("app.main.index_document_chunks", lambda **kwargs: 1)

    pdf_resp = client.post(
        "/api/documents/upload",
        files={"file": ("policy.pdf", _make_pdf_bytes(), "application/pdf")},
    )
    assert pdf_resp.status_code == 200
    body = pdf_resp.json()
    assert body["document_id"].startswith("doc_")
    assert body["total_pages"] == 1
    assert body["total_chunks"] >= 1

    docx_resp = client.post(
        "/api/documents/upload",
        files={
            "file": (
                "terms.docx",
                _make_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_resp.status_code == 200
    assert docx_resp.json()["filename"] == "terms.docx"


def test_upload_rejects_unsupported_empty_and_corrupted(tmp_path):
    db = tmp_path / "app.db"
    with pytest.raises(ValueError, match="Unsupported"):
        process_uploaded_document("notes.txt", b"hello", db_path=db)

    with pytest.raises(ValueError, match="empty"):
        process_uploaded_document("empty.pdf", b"", db_path=db)

    with pytest.raises(ValueError, match="Invalid PDF"):
        process_uploaded_document("fake.pdf", b"not a pdf", db_path=db)

    with pytest.raises(ValueError, match="Invalid DOCX"):
        process_uploaded_document("fake.docx", b"not a docx", db_path=db)


def test_chunking_preserves_metadata_and_overlap():
    pages = [(1, "Paragraph one.\n\nParagraph two.\n\nParagraph three.")]
    chunks = chunk_pages("doc_test", pages, chunk_size=5, chunk_overlap=2)
    assert len(chunks) >= 2
    assert all(c["document_id"] == "doc_test" for c in chunks)
    assert all(c["page_number"] == 1 for c in chunks)


def test_upload_unsupported_returns_415():
    resp = client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert resp.status_code == 415


def test_document_list_get_and_delete(tmp_path, monkeypatch):
    db = tmp_path / "app.db"
    monkeypatch.setattr("app.services.document_service.APP_DB_PATH", db)
    monkeypatch.setattr("app.main.index_document_chunks", lambda **kwargs: 1)
    monkeypatch.setattr("app.main.delete_document_vectors", lambda doc_id: None)

    upload_resp = client.post(
        "/api/documents/upload",
        files={"file": ("handbook.pdf", _make_pdf_bytes(), "application/pdf")},
    )
    assert upload_resp.status_code == 200
    doc_id = upload_resp.json()["document_id"]

    list_resp = client.get("/api/documents")
    assert list_resp.status_code == 200
    assert any(d["document_id"] == doc_id for d in list_resp.json())

    get_resp = client.get(f"/api/documents/{doc_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["original_filename"] == "handbook.pdf"

    del_resp = client.delete(f"/api/documents/{doc_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "deleted"

    assert client.get(f"/api/documents/{doc_id}").status_code == 404
    assert client.delete(f"/api/documents/{doc_id}").status_code == 404
