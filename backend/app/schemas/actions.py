from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ActionResult(BaseModel):
    """Structured result from the deterministic action router."""

    model_config = ConfigDict(extra="forbid")

    tool_name: str | None = Field(default=None)
    status: Literal["executed", "escalated", "not_found", "skipped"]
    data: dict[str, Any] | None = Field(default=None)
