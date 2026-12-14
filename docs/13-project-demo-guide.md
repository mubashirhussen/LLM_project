# 13 — Project Demo Guide

1. **Start Backend** (in `backend\` with `(.venv)` active):
   ```powershell
   uvicorn app.main:app --reload --port 8000
   ```
2. **Start Frontend** (in `LLM_project\`):
   ```powershell
   python -m http.server 5500 --bind 127.0.0.1 --directory frontend
   ```
3. **Open App**: Visit `http://127.0.0.1:5500` and confirm **Backend Connected** in the sidebar.
4. **Demo Classification & Action Routing**:
   - Send `"Where is my order ORD-1001?"` → expand **Classification Details** and **Action Result Details** (`order_lookup`, `Shipped`).
   - Send `"My payment was deducted twice."` → shows `create_support_ticket` (`escalated`, `TKT-...`).
5. **Demo Document Upload**:
   - Click **Documents** in the header, upload a `.pdf` or `.docx`, and show it listed with page/chunk counts.
6. **Demo Audit History**:
   - Click **Audit History** in the header to show recent JSONL audit records.
7. **Demo Tests & Evaluation** (in `backend\`):
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -v tests/
   .\.venv\Scripts\python.exe -m app.evaluation.run
   ```
