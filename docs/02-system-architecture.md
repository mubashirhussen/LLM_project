# 02 — System Architecture

## High-Level Architecture

```mermaid
flowchart LR
    UI["Vanilla JS Frontend (port 5500)"] -->|REST / SSE| API["FastAPI Backend (port 8000)"]
    API --> S1["Stage 1: IngestionRequest + Groq/Instructor"]
    S1 --> S2["Stage 2: Deterministic Agent Loop & Action Router"]
    S2 -->|order_tracking| ORD["orders.json"]
    S2 -->|payment_issue / high risk| TKT["tickets.jsonl"]
    S2 -->|skipped| RAG["rag_service.py (kb/*.md)"]
    S2 --> S3["Stage 3: Grounded Markdown Response"]
    S3 --> DB["SQLite (conversations & messages)"]
    S3 --> AUD["audit.jsonl"]
    DOC["POST /api/documents/upload"] --> EXT["PyMuPDF / python-docx + tiktoken chunking"]
    EXT --> EMB["Sentence Transformers + ChromaDB"]
```

## Components
- **Frontend (`frontend/`)**: Plain HTML/CSS/JS chat UI with expandable Classification Details, Action Result Details, Documents upload/list/delete panel, and Audit History drawer.
- **API Layer (`backend/app/main.py`)**: FastAPI app exposing `/health`, `/api/analyze`, `/api/analyze/stream`, `/api/history`, `/api/tickets`, `/api/documents/*`, and `/api/conversations/*`.
- **Services (`backend/app/services/`)**: Modular business logic for classification, action routing, RAG, embeddings, ChromaDB, SQLite conversations, rate limiting, and audit logging.
