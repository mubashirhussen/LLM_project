# 01 — Project Overview

## Problem Statement
In enterprise customer support, passing raw user messages directly to an LLM and letting the LLM trigger backend actions is unsafe: prompt injections can hijack behavior, and unvalidated outputs can break downstream services.

## Objectives
1. Validate every incoming message with strict **Pydantic v2** rules.
2. Classify intent, risk, and priority using **Groq + Instructor** into a strict schema.
3. Route actions deterministically in Python—never letting the LLM invoke tools directly.
4. Ground answers in validated classification data, tool results, and retrieved knowledge-base/document context.
5. Persist conversation history in **SQLite**, audit events in **JSONL**, and evaluate retrieval quality reproducibly.

## Technology Stack
- **Backend**: Python 3.10+, FastAPI, Pydantic v2, Groq SDK, Instructor, `tiktoken`, `python-dotenv`
- **Document & Vector**: PyMuPDF (`fitz`), `python-docx`, `sentence-transformers`, `chromadb`
- **Storage**: SQLite (`backend/data/app.db`), JSONL (`audit.jsonl`, `tickets.jsonl`), JSON (`orders.json`)
- **Frontend**: Plain HTML, CSS, and vanilla JavaScript (`marked` + `DOMPurify` for safe Markdown)
- **Testing & Evaluation**: `pytest`, `httpx`, `app.evaluation.run`

## Current Limitations
- Order lookup (`orders.json`) and ticket creation (`tickets.jsonl`) are local mock/file-backed services, not live ERP/CRM integrations.
- Session IDs (`X-Session-Id`) are identifiers for conversation isolation, not authenticated multi-user tokens.
- `POST /api/analyze` currently uses `rag_service.py` (static `backend/data/kb/*.md`) for `skipped` intents; uploaded PDF/DOCX vectors are stored in ChromaDB (`vector_store.py`) and ready to be wired into `/api/analyze` if desired.
