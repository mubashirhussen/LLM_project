from app.services.rag_service import retrieve_kb_context


def test_rag_retrieves_refund_policy():
    results = retrieve_kb_context("What is your refund policy for returns?")
    assert len(results) >= 1
    assert any(item["doc_id"].startswith("refund_policy") for item in results)


def test_rag_retrieves_password_reset():
    results = retrieve_kb_context("How can I reset my password?")
    assert len(results) >= 1
    assert any(item["doc_id"].startswith("account_security") for item in results)


def test_rag_handles_empty_query():
    assert retrieve_kb_context("") == []
