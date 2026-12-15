from app.services.vector_store import (
    delete_document_vectors,
    index_document_chunks,
    search_chunks,
)


def _mock_embed(text: str) -> list[float]:
    t = text.lower()
    if "leave" in t or "vacation" in t:
        return [1.0, 0.0, 0.0]
    if "payment" in t or "refund" in t:
        return [0.0, 1.0, 0.0]
    return [0.0, 0.0, 1.0]


def _mock_embed_batch(texts: list[str]) -> list[list[float]]:
    return [_mock_embed(t) for t in texts]


def test_vector_store_index_search_filter_and_delete(tmp_path):
    chroma_dir = tmp_path / "chroma"
    chunks = [
        {
            "chunk_id": "doc1_chunk_000",
            "chunk_index": 0,
            "page_number": 1,
            "text": "Employees receive 20 days of paid leave per year.",
        },
        {
            "chunk_id": "doc1_chunk_001",
            "chunk_index": 1,
            "page_number": 2,
            "text": "Payment terms are net 30 days.",
        },
    ]

    count = index_document_chunks(
        document_id="doc_1",
        filename="policy.pdf",
        chunks=chunks,
        persist_dir=chroma_dir,
        embed_fn=_mock_embed_batch,
    )
    assert count == 2

    results = search_chunks(
        query="What is the leave policy?",
        top_k=2,
        relevance_threshold=0.5,
        persist_dir=chroma_dir,
        query_embed_fn=_mock_embed,
    )
    assert len(results) == 1
    assert results[0]["chunk_id"] == "doc1_chunk_000"
    assert results[0]["document_id"] == "doc_1"

    # Filter by non-existent document returns empty
    assert (
        search_chunks(
            query="leave",
            document_id="doc_missing",
            persist_dir=chroma_dir,
            query_embed_fn=_mock_embed,
        )
        == []
    )

    # Delete removes vectors
    delete_document_vectors("doc_1", persist_dir=chroma_dir)
    assert (
        search_chunks(
            query="leave",
            persist_dir=chroma_dir,
            query_embed_fn=_mock_embed,
        )
        == []
    )
