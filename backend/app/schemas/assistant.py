from pydantic import Field

from app.schemas.actions import ActionResult
from app.schemas.ingestion import IngestionResult


class AssistantResult(IngestionResult):
    """Final response: intent analysis, optional action result, and generated answer."""

    action_result: ActionResult | None = Field(
        default=None,
        description="Result of the deterministic action router.",
    )
    response_markdown: str = Field(
        min_length=1,
        description="LLM-generated answer formatted as Markdown.",
    )
