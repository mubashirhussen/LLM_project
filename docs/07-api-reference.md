# 07 — API Reference

| Method | Endpoint | Purpose | Status Codes |
|---|---|---|---|
| `GET` | `/health` | Health check | `200` |
| `POST` | `/api/analyze` | Run full firewall + RAG + action pipeline | `200`, `422`, `429`, `502` |
| `POST` | `/api/analyze/stream` | SSE streaming pipeline | `200`, `422`, `429` |
| `GET` | `/api/history?limit=20` | Recent audit log entries (1–100) | `200` |
| `GET` | `/api/tickets?limit=20` | Recent escalation tickets (1–100) | `200` |
| `POST` | `/api/documents/upload` | Upload & index `.pdf` or `.docx` | `200`, `400`, `415` |
| `GET` | `/api/documents` | List uploaded documents | `200` |
| `GET` | `/api/documents/{document_id}` | Get document metadata | `200`, `404` |
| `DELETE` | `/api/documents/{document_id}` | Delete document metadata & vectors | `200`, `404` |
| `GET` | `/api/conversations?limit=20` | List recent conversations | `200` |
| `GET` | `/api/conversations/{session_id}` | Get conversation & messages | `200`, `404` |
| `DELETE` | `/api/conversations/{session_id}` | Delete conversation & messages | `200`, `404` |
