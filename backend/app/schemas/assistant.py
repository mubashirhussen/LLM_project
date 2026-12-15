from pydantic import Field

from app.schemas.actions import ActionResult
from app.schemas.documents import SourceReference
from app.schemas.ingestion import IngestionResult


class AssistantResult(IngestionResult):
    """Final response: intent analysis, optional action result, and generated answer."""

    session_id: str | None = Field(
        default=None,
        description="Persistent conversation session ID.",
    )
    action_result: ActionResult | None = Field(
        default=None,
        description="Result of the deterministic action router.",
    )
    sources: list[SourceReference] = Field(
        default_factory=list,
        description="Retrieved document source references.",
    )
    response_markdown: str = Field(
        min_length=1,
        description="LLM-generated answer formatted as Markdown.",
    )
