# 05 — RAG and Vector Database

## Document Ingestion Pipeline
1. **Validation**: `POST /api/documents/upload` checks `.pdf`/`.docx` extension (`HTTP 415` otherwise), size limit (`MAX_UPLOAD_SIZE_MB=10`), and magic bytes (`%PDF` / `PK`).
2. **Extraction**: `document_service.py` uses **PyMuPDF** (`fitz`) for page-by-page PDF text and **python-docx** for DOCX paragraphs.
3. **Chunking**: `chunking_service.py` uses `tiktoken` (`cl100k_base`) with `CHUNK_SIZE=800` and `CHUNK_OVERLAP=120`, preserving page numbers and paragraph boundaries.
4. **Embeddings & ChromaDB**: `embedding_service.py` lazily loads `sentence-transformers/all-MiniLM-L6-v2` (normalized vectors) and `vector_store.py` upserts chunks into persistent ChromaDB (`enterprise_documents`, cosine space).

## Semantic Retrieval
`search_chunks(query, document_id, top_k=5, relevance_threshold=0.35)` converts ChromaDB cosine distance to similarity (`1.0 - distance`) and filters out chunks below `relevance_threshold`.
