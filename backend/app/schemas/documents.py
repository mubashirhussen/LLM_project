from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DocumentMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    original_filename: str = Field(min_length=1)
    file_type: Literal["pdf", "docx"]
    upload_timestamp: str = Field(min_length=1)
    total_pages: int = Field(ge=1)
    total_chunks: int = Field(ge=0)
    processing_status: Literal["processed", "failed"]


class DocumentUploadResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    filename: str
    status: Literal["processed", "failed"]
    total_pages: int
    total_chunks: int
    message: str


class SourceReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    filename: str
    page_number: int | None = None
    chunk_id: str
