import fitz
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.ingestion import IngestionResult
from app.services.rag_service import retrieve_rag_context

client = TestClient(app)


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _mock_embed(text: str) -> list[float]:
    t = text.lower()
    if "travel" in t or "reimbursement" in t:
        return [1.0, 0.0, 0.0]
    return [0.0, 0.0, 1.0]


def _mock_embed_batch(texts: list[str]) -> list[list[float]]:
    return [_mock_embed(t) for t in texts]


def test_e2e_upload_analyze_and_delete(tmp_path, monkeypatch):
    chroma_dir = tmp_path / "chroma"
    db_path = tmp_path / "app.db"
    audit_path = tmp_path / "audit.jsonl"

    monkeypatch.setattr("app.services.document_service.APP_DB_PATH", db_path)
    monkeypatch.setattr("app.services.session_service.APP_DB_PATH", db_path)
    monkeypatch.setattr("app.services.audit_service.AUDIT_LOG_PATH", audit_path)
    monkeypatch.setattr("app.services.vector_store.CHROMA_PERSIST_DIRECTORY", chroma_dir)
    monkeypatch.setattr("app.services.vector_store.embed_texts", _mock_embed_batch)
    monkeypatch.setattr("app.services.vector_store.embed_query", _mock_embed)
    monkeypatch.setattr("app.main.is_rate_limited", lambda ip: False)

    # 1. Upload PDF
    pdf_bytes = _make_pdf("Travel reimbursement is capped at $150 per day.")
    up_resp = client.post(
        "/api/documents/upload",
        files={"file": ("travel.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_resp.status_code == 200
    doc_id = up_resp.json()["document_id"]

    # 2. Analyze question about uploaded PDF
    captured_kb: list[dict] = []

    def _mock_generate(intent_result, action_result=None, kb_context=None):
        captured_kb.extend(kb_context or [])
        return "Travel reimbursement is capped at $150 per day."

    monkeypatch.setattr(
        "app.main.analyze_message",
        lambda msg: IngestionResult(
            intent="general_question",
            risk_profile="low",
            priority="low",
            requires_action=False,
            summary="What is the travel reimbursement cap?",
        ),
    )
    monkeypatch.setattr("app.main.generate_response", _mock_generate)

    an_resp = client.post(
        "/api/analyze",
        json={"message": "What is the travel reimbursement cap?"},
    )
    assert an_resp.status_code == 200
    assert any(c.get("document_id") == doc_id for c in captured_kb)

    # 3. Delete document and verify it is no longer retrieved
    del_resp = client.delete(f"/api/documents/{doc_id}")
    assert del_resp.status_code == 200

    captured_kb.clear()
    an_resp_after = client.post(
        "/api/analyze",
        json={"message": "What is the travel reimbursement cap?"},
    )
    assert an_resp_after.status_code == 200
    assert not any(c.get("document_id") == doc_id for c in captured_kb)


def test_rag_graceful_fallback_when_vector_store_fails(monkeypatch):
    def _boom(**kwargs):
        raise RuntimeError("ChromaDB unavailable")

    monkeypatch.setattr("app.services.vector_store.search_chunks", _boom)
    results = retrieve_rag_context("How can I reset my password?")
    assert len(results) >= 1
    assert any(r["doc_id"].startswith("account_security") for r in results)
