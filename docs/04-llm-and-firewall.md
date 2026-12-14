# 04 — LLM & Firewall Design

## Why Groq + Instructor + Pydantic?
- **Groq**: Low-latency inference for classification and Markdown generation.
- **Instructor**: Wraps the Groq client so responses are automatically retried (`max_retries=2`) until they match `IngestionResult`.
- **Pydantic v2**: Enforces `Literal[...]` enums (`intent`, `risk_profile`, `priority`) and `ConfigDict(extra="forbid")`.

## Prompt Injection Protection
1. `SYSTEM_PROMPT` in `llm_service.py` explicitly instructs the model to treat user text as untrusted data.
2. `response_service.py` **never receives the raw user message**—only the validated `IngestionResult`, `ActionResult`, and `kb_context`.
3. The LLM **never** selects or executes Python functions; `action_router.py` uses deterministic `if/elif` rules.
