# 14 — Troubleshooting Guide

| Issue | Cause | Fix |
|---|---|---|
| `npm run dev` fails with `ENOENT package.json` | Project uses Python + plain HTML/JS, not Node.js | Run `uvicorn` (backend) and `python -m http.server 5500 --directory frontend` |
| `404 File not found` on port `5500` | `http.server` started from `backend\` without `..\frontend` | Run from project root with `--directory frontend` |
| `{"detail":"Not Found"}` on port `8000` | Normal: `8000` is the API server | Open `http://127.0.0.1:5500` for the UI |
| `502 Bad Gateway` / `model_not_found` | Invalid `GROQ_API_KEY` or retired `GROQ_MODEL` | Set `GROQ_MODEL=openai/gpt-oss-120b` and valid key in `backend/.env` |
| `415 Unsupported Media Type` on upload | File is not `.pdf` or `.docx` | Upload a valid `.pdf` or `.docx` file |
| `pytest` fails with `ModuleNotFoundError: app` | Run from project root instead of `backend\` | `cd backend; .\.venv\Scripts\python.exe -m pytest -v tests/` |
