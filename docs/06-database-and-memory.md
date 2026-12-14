# 06 — Database and Memory

## SQLite Persistence (`backend/data/app.db`)
- **`documents` table**: Stores `document_id`, `original_filename`, `file_type`, `upload_timestamp`, `total_pages`, `total_chunks`, `processing_status`.
- **`conversations` table**: Stores `session_id` (PK), `title`, `created_at`, `updated_at`.
- **`messages` table**: Stores `message_id` (PK), `session_id` (FK with `ON DELETE CASCADE`), `role` (`user`/`assistant`), `content`, `timestamp`, `intent`, `risk_profile`, `priority`, `retrieval_status`, indexed on `(session_id, timestamp)`.

## Audit & Ticket Logs
- **`backend/data/audit.jsonl`**: Append-only, thread-safe JSONL log of every processed request and `502` failure, with sensitive-pattern redaction.
- **`backend/data/tickets.jsonl`**: Append-only JSONL store of escalated support tickets (`TKT-...`).
