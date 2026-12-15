from typing import Any

from pydantic import BaseModel, Field


class EvalCase(BaseModel):
    question_id: str
    question: str
    relevant_doc_ids: list[str] = Field(default_factory=list)
    relevant_chunk_ids: list[str] = Field(default_factory=list)
    expected_answer: str
    expected_facts: list[str] = Field(default_factory=list)


class RetrievalMetrics(BaseModel):
    k: int
    precision_at_k: float
    recall_at_k: float
    mrr: float
    hit_rate_at_k: float


class AnswerQualityMetrics(BaseModel):
    relevance: float
    faithfulness: float
    completeness: float
    citation_accuracy: float


class EvalReport(BaseModel):
    evaluation_name: str
    timestamp_utc: str
    dataset_name: str
    total_questions: int
    evaluated_questions: int
    retrieval: dict[str, RetrievalMetrics]
    answer_quality: AnswerQualityMetrics | None = None
    per_question: list[dict[str, Any]] = Field(default_factory=list)
