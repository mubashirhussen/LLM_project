from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ConversationSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    title: str | None = None
    created_at: str
    updated_at: str
    message_count: int = Field(ge=0)


class MessageRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    timestamp: str
    intent: str | None = None
    risk_profile: str | None = None
    priority: str | None = None
    retrieval_status: str | None = None


class ConversationDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    title: str | None = None
    created_at: str
    updated_at: str
    messages: list[MessageRecord] = Field(default_factory=list)
