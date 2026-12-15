import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path

from app.evaluation.retrieval_metrics import (
    hit_rate_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from app.evaluation.schemas import EvalCase, EvalReport, RetrievalMetrics
from app.services.rag_service import retrieve_kb_context

_DEFAULT_DATASET = Path(__file__).resolve().parent / "datasets" / "rag_baseline.json"
_DEFAULT_OUTPUT = Path(__file__).resolve().parents[2] / "evaluation_reports"


def run_evaluation(
    dataset_path: Path = _DEFAULT_DATASET,
    output_dir: Path = _DEFAULT_OUTPUT,
    k_values: list[int] | None = None,
) -> EvalReport:
    k_list = k_values or [1, 3, 5]
    raw_cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    cases = [EvalCase(**item) for item in raw_cases]

    per_question: list[dict] = []
    for case in cases:
        max_k = max(k_list)
        retrieved = retrieve_kb_context(case.question, top_k=max_k)
        retrieved_ids = [c["doc_id"] for c in retrieved]
        per_question.append(
            {
                "question_id": case.question_id,
                "question": case.question,
                "retrieved_ids": retrieved_ids,
                "relevant_ids": case.relevant_chunk_ids,
            }
        )

    retrieval_summary: dict[str, RetrievalMetrics] = {}
    for k in k_list:
        p_scores, r_scores, mrr_scores, h_scores = [], [], [], []
        for row in per_question:
            rel = set(row["relevant_ids"])
            ret = row["retrieved_ids"]
            p_scores.append(precision_at_k(ret, rel, k))
            r_scores.append(recall_at_k(ret, rel, k))
            mrr_scores.append(reciprocal_rank(ret, rel))
            h_scores.append(hit_rate_at_k(ret, rel, k))
        n = len(per_question) or 1
        retrieval_summary[f"k={k}"] = RetrievalMetrics(
            k=k,
            precision_at_k=round(sum(p_scores) / n, 4),
            recall_at_k=round(sum(r_scores) / n, 4),
            mrr=round(sum(mrr_scores) / n, 4),
            hit_rate_at_k=round(sum(h_scores) / n, 4),
        )

    report = EvalReport(
        evaluation_name="rag_baseline",
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        dataset_name=dataset_path.name,
        total_questions=len(cases),
        evaluated_questions=len(per_question),
        retrieval=retrieval_summary,
        per_question=per_question,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "latest_report.json").write_text(
        report.model_dump_json(indent=2), encoding="utf-8"
    )
    with (output_dir / "latest_report.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["question_id", "retrieved_ids", "relevant_ids"])
        for row in per_question:
            writer.writerow(
                [row["question_id"], ";".join(row["retrieved_ids"]), ";".join(row["relevant_ids"])]
            )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RAG evaluation.")
    parser.add_argument("--dataset", type=Path, default=_DEFAULT_DATASET)
    parser.add_argument("--output-dir", type=Path, default=_DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = run_evaluation(dataset_path=args.dataset, output_dir=args.output_dir)
    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
