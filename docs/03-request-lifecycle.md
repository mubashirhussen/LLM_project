# 03 — Request Lifecycle

When a user sends a message to `POST /api/analyze`:

1. **Rate Limiting**: `is_rate_limited(client_ip)` checks sliding-window limits (20 req/60s); returns `HTTP 429` if exceeded.
2. **Input Validation**: `IngestionRequest` trims whitespace, enforces 1–5000 chars, and rejects extra fields (`extra="forbid"`) with `HTTP 422`.
3. **Stage 1 — Classification**: `analyze_message(message)` calls Groq via Instructor (`temperature=0`, `max_retries=2`) returning a validated `IngestionResult`. Local `tiktoken` estimates input tokens.
4. **Stage 2 — Bounded Agent Loop**: `run_agent_loop(result)` runs `route_and_execute(result)`:
   - `requires_action=False` → `status="skipped"`
   - `risk_profile="high"` or `intent="payment_issue"` → `create_support_ticket()` (`status="escalated"`)
   - `intent="current_time"` → `get_current_utc_time()` (`status="executed"`)
   - `intent="order_tracking"` → `lookup_order()` (`status="executed"` or `"not_found"`)
   - If `status="skipped"`, `retrieve_kb_context()` fetches relevant `kb/*.md` snippets.
5. **Stage 3 — Grounded Response**: `generate_response(result, action_result, kb_context)` calls Groq (`temperature=0.3`) with **only** validated fields—never the raw user prompt.
6. **Persistence & Audit**: `save_turn()` persists user + assistant messages to SQLite (`app.db`), and `record_audit_event()` appends to `audit.jsonl`.
7. **Response**: Returns `AssistantResult` (`HTTP 200`), or `HTTP 502` (with `record_failure_event`) if LLM/validation fails.
