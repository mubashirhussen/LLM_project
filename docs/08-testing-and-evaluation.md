# 08 — Testing and Evaluation

## Automated Tests (`pytest`)
Run from `backend/`:
```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/
```
* **47 tests** pass across `test_actions.py`, `test_agent_loop.py`, `test_api.py`, `test_audit.py`, `test_conversations.py`, `test_documents.py`, `test_evals.py`, `test_evaluation_module.py`, `test_ingestion.py`, `test_rag.py`, and `test_vector_store.py`.
* External Groq calls and embedding models are mocked in unit tests using `monkeypatch` and `tmp_path`.

## RAG Evaluation (`python -m app.evaluation.run`)
Run from `backend/`:
```powershell
.\.venv\Scripts\python.exe -m app.evaluation.run
```
* Evaluates `app/evaluation/datasets/rag_baseline.json` (5 questions) on **Precision@K**, **Recall@K**, **MRR**, and **Hit Rate@K** for `K = 1, 3, 5`.
* Saves `latest_report.json` and `latest_report.csv` to `backend/evaluation_reports/`.
* Baseline results: `Precision@1 = 0.8`, `Recall@1 = 0.8`, `MRR = 0.8`, `Hit Rate@1 = 0.8`.
