# 10 — Technical Interview Preparation

A curated Q&A guide grounded in the actual implementation of **Enterprise Structured Ingestion Firewall**.

## 1. Project Overview & Architecture
1. **What problem does this project solve?** It prevents untrusted user prompts from directly triggering backend actions or breaking downstream systems by enforcing Pydantic schema validation and deterministic Python routing.
2. **Why separate classification (Stage 1) from response generation (Stage 3)?** Stage 3 only receives validated fields (`intent`, `risk_profile`, `summary`, `action_result`, `kb_context`), never the raw user prompt, reducing prompt-injection risk.
3. **Why use FastAPI?** FastAPI provides automatic Pydantic v2 validation, OpenAPI `/docs`, async file uploads (`UploadFile`), and `StreamingResponse` for SSE.

## 2. Pydantic, Instructor & Groq
4. **What does `ConfigDict(extra="forbid")` do?** It rejects any unexpected JSON fields (like `session_id` in `IngestionRequest`) with `HTTP 422`.
5. **Why use Instructor with Groq?** Instructor wraps the Groq client to enforce `response_model=IngestionResult` and automatically retries (`max_retries=2`) if the LLM output fails Pydantic validation.
6. **Why `temperature=0` for classification and `0.3` for responses?** `0` gives deterministic classification; `0.3` allows natural-sounding Markdown replies.

## 3. Deterministic Action Routing & Security
7. **How are tools executed?** `action_router.py` inspects the validated `IngestionResult` in Python (`if/elif`) and calls allowlisted functions (`order_lookup`, `create_support_ticket`, `get_current_utc_time`). The LLM never chooses or invokes tools.
8. **How are payment issues handled?** Any `payment_issue` or `risk_profile == "high"` with `requires_action=True` escalates to `create_support_ticket`, writing a `TKT-...` record to `tickets.jsonl`.
9. **How do you protect audit logs?** `audit_service.py` redacts card-like numbers and `password=`/`otp=`/`token=` patterns before appending to `audit.jsonl`.

## 4. Document Ingestion, Embeddings, ChromaDB & RAG
10. **How are uploaded documents validated?** `document_service.py` checks `.pdf`/`.docx` extensions (`HTTP 415`), max size (`10 MB`), and magic bytes (`%PDF` / `PK`).
11. **How does chunking work?** `chunking_service.py` uses `tiktoken` (`cl100k_base`) with `CHUNK_SIZE=800` and `CHUNK_OVERLAP=120`, preserving page numbers and paragraph boundaries.
12. **How are embeddings generated?** `embedding_service.py` lazily loads `sentence-transformers/all-MiniLM-L6-v2` once (singleton) and normalizes vectors for cosine similarity.
13. **How does ChromaDB retrieval work?** `vector_store.py` stores chunks in a persistent `enterprise_documents` collection and filters results by `similarity = 1 - cosine_distance >= 0.35`.

## 5. SQLite Persistence, Testing & Evaluation
14. **How is conversation memory persisted?** `session_service.py` uses SQLite (`app.db`) with `conversations` and `messages` tables, `ON DELETE CASCADE`, and an index on `(session_id, timestamp)`.
15. **How do you test without spending Groq API credits?** `pytest` tests (`47 passed`) use `monkeypatch` to mock `analyze_message`, `generate_response`, and `index_document_chunks`, plus `tmp_path` for isolated SQLite/ChromaDB/JSONL files.
16. **How do you evaluate RAG?** `python -m app.evaluation.run` computes **Precision@K**, **Recall@K**, **MRR**, and **Hit Rate@K** on `rag_baseline.json` and outputs JSON + CSV reports.
