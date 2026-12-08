from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.actions import ActionResult


class AuditRecord(BaseModel):
    """Persistent JSONL audit record for a processed request."""

    model_config = ConfigDict(extra="forbid")

    timestamp: str
    message_preview: str
    intent: str
    risk_profile: str
    priority: str
    requires_action: bool
    action_result: ActionResult | dict[str, Any] | None = None
    estimated_input_tokens: int = Field(default=0, ge=0)
