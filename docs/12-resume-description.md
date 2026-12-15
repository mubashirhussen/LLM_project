# 12 — Résumé Description

**Project Title:** Enterprise Structured Ingestion Firewall with RAG  
**One-Line Summary:** A security-first FastAPI and LLM customer-support platform that enforces Pydantic schema validation, deterministic tool routing, SQLite conversation memory, and ChromaDB-backed document retrieval.  
**Tech Stack:** Python, FastAPI, Pydantic v2, Groq API, Instructor, `tiktoken`, SQLite, PyMuPDF, `python-docx`, Sentence Transformers, ChromaDB, HTML/CSS/Vanilla JS, `pytest`.

### Résumé Bullet Points
- Architected a multi-stage **LLM Ingestion Firewall** using **FastAPI**, **Pydantic v2**, and **Instructor** (`temperature=0`, `max_retries=2`) to classify user intents and risk profiles while blocking unvalidated outputs and prompt-injection attempts.
- Built a **deterministic Python action router** and bounded agent loop (`route_and_execute`) that maps validated intents to allowlisted tools (order lookup, UTC time, and ticket escalation) without granting the LLM direct tool-execution access.
- Implemented **PDF/DOCX ingestion** (`PyMuPDF`, `python-docx`), token-aware chunking (`tiktoken`), and persistent **ChromaDB** vector indexing using `sentence-transformers/all-MiniLM-L6-v2` embeddings.
- Added **SQLite conversation persistence**, thread-safe **JSONL audit logging** with sensitive-data redaction, per-IP rate limiting, a **47-test `pytest` suite**, and a reproducible **RAG evaluation CLI** (`Precision@K`, `Recall@K`, `MRR`, `Hit Rate@K`).
