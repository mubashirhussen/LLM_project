# 11 — Project Presentation Scripts

## 30-Second Explanation
"I built an **Enterprise Structured Ingestion Firewall** using Python, FastAPI, Pydantic, and Groq. Instead of letting an LLM directly trigger backend actions, every user message is first classified into a strict Pydantic schema, routed deterministically in Python to allowlisted tools or RAG context, and logged to SQLite and JSONL audit trails."

## 1-Minute Explanation
"In enterprise support, raw user prompts can contain prompt injections or ambiguous requests. My project solves this with a 4-stage pipeline:
1. **Stage 1**: Validates input with Pydantic (`extra='forbid'`) and classifies intent, risk, and priority using Groq + Instructor.
2. **Stage 2**: A deterministic Python action router executes allowlisted tools (order lookup, UTC time, or ticket escalation) or retrieves policy context via RAG.
3. **Stage 3**: A second LLM call generates a grounded Markdown answer using only validated fields—never the raw user prompt.
4. **Stage 4**: Conversations persist in SQLite, audit events in JSONL, and uploaded PDF/DOCX documents are chunked and indexed in ChromaDB."

## What I Learned & Next Steps
- **Learned**: Enforcing strict schemas with Instructor/Pydantic, building deterministic agent loops, token-aware chunking, vector search with ChromaDB, and writing mocked `pytest` suites.
- **Next**: Integrating live ERP/CRM APIs to replace mock `orders.json`/`tickets.jsonl` and adding user authentication.
