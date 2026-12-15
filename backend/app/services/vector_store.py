from pathlib import Path
from typing import Any, Callable

import chromadb

from app.config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIRECTORY,
    RETRIEVAL_RELEVANCE_THRESHOLD,
    RETRIEVAL_TOP_K,
)
from app.services.embedding_service import embed_query, embed_texts


def get_collection(
    persist_dir: Path = CHROMA_PERSIST_DIRECTORY,
    collection_name: str = CHROMA_COLLECTION_NAME,
):
    """Return a persistent ChromaDB collection using cosine similarity."""
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def index_document_chunks(
    document_id: str,
    filename: str,
    chunks: list[dict[str, Any]],
    persist_dir: Path = CHROMA_PERSIST_DIRECTORY,
    embed_fn: Callable[[list[str]], list[list[float]]] = embed_texts,
) -> int:
    """Embed and upsert document chunks into ChromaDB."""
    if not chunks:
        return 0
    collection = get_collection(persist_dir=persist_dir)
    ids = [c["chunk_id"] for c in chunks]
    texts = [c["text"] for c in chunks]
    embeddings = embed_fn(texts)
    metadatas = [
        {
            "chunk_id": c["chunk_id"],
            "document_id": document_id,
            "chunk_index": int(c["chunk_index"]),
            "page_number": int(c["page_number"]) if c.get("page_number") is not None else 0,
            "filename": filename,
        }
        for c in chunks
    ]
    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )
    return len(ids)


def search_chunks(
    query: str,
    document_id: str | None = None,
    top_k: int = RETRIEVAL_TOP_K,
    relevance_threshold: float = RETRIEVAL_RELEVANCE_THRESHOLD,
    persist_dir: Path = CHROMA_PERSIST_DIRECTORY,
    query_embed_fn: Callable[[str], list[float]] = embed_query,
) -> list[dict[str, Any]]:
    """Retrieve semantically similar chunks above the relevance threshold."""
    if not query or not query.strip():
        return []
    collection = get_collection(persist_dir=persist_dir)
    if collection.count() == 0:
        return []

    query_vec = query_embed_fn(query)
    where_filter = {"document_id": document_id} if document_id else None
    n_results = min(top_k, collection.count())

    results = collection.query(
        query_embeddings=[query_vec],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    matches: list[dict[str, Any]] = []
    for text, meta, dist in zip(docs, metas, distances):
        # For cosine space in ChromaDB, similarity = 1 - cosine_distance.
        similarity = 1.0 - float(dist)
        if similarity < relevance_threshold:
            continue
        matches.append(
            {
                "chunk_id": meta.get("chunk_id", ""),
                "document_id": meta.get("document_id", ""),
                "filename": meta.get("filename", ""),
                "page_number": meta.get("page_number") or None,
                "chunk_text": text,
                "similarity": round(similarity, 4),
            }
        )
    return matches


def delete_document_vectors(
    document_id: str,
    persist_dir: Path = CHROMA_PERSIST_DIRECTORY,
) -> None:
    """Remove all vectors associated with document_id from ChromaDB."""
    collection = get_collection(persist_dir=persist_dir)
    collection.delete(where={"document_id": document_id})
