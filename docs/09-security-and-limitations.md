# 09 — Security and Limitations

## Security Measures Implemented
- **Input Firewall**: `IngestionRequest` enforces `extra="forbid"`, length 1–5000, and blank-message rejection.
- **Prompt Injection Defense**: Stage 3 (`response_service.py`) never sees the raw user prompt; `action_router.py` uses deterministic Python `if/elif` rules.
- **Upload Validation**: Validates `.pdf`/`.docx` extensions (`415`), max size (`10 MB`), and file magic bytes (`%PDF` / `PK`).
- **Audit Redaction**: `audit_service.py` redacts card-like digit sequences and `password=`/`otp=`/`token=` patterns before writing `audit.jsonl`.
- **Rate Limiting**: Sliding-window per-IP rate limiter (`20` req/min) on `/api/analyze` and `/api/analyze/stream`.
- **Secrets**: Stored in `backend/.env` (excluded from Git via `.gitignore`).

## Current Limitations
- No user authentication/authorization; `session_id` is an identifier, not an auth token.
- No formal penetration testing or production WAF/TLS termination (local dev setup).
