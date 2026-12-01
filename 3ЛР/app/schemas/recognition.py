"""Immutable Pydantic schemas used by the HTTP interface."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

RecognitionStatus = Literal["completed", "failed"]


class RecognitionUpdate(BaseModel):
    """Payload for changing the user-corrected text of a recognition."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    corrected_text: str = Field(min_length=1, description="New corrected recognition text.")

    @field_validator("corrected_text")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("corrected_text must not be blank")
        return value


class RecognitionImageRead(BaseModel):
    """Read-only metadata of the image linked to a recognition, if present."""

    model_config = ConfigDict(from_attributes=True, frozen=True)

    recognition_id: int
    file_name: str
    content_type: str
    storage_path: str
    file_size_bytes: int
    sha256: str | None
    created_at: datetime


class RecognitionRead(BaseModel):
    """Immutable representation returned to API clients."""

    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int
    recognized_text: str | None
    corrected_text: str | None
    confidence: float | None
    status: RecognitionStatus
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    image: RecognitionImageRead | None = None


class RecognitionPage(BaseModel):
    """Paginated collection response."""

    model_config = ConfigDict(frozen=True)

    items: tuple[RecognitionRead, ...]
    total: int
    offset: int
    limit: int


class ErrorResponse(BaseModel):
    """Common error representation."""

    model_config = ConfigDict(frozen=True)

    detail: str


class HealthResponse(BaseModel):
    """Service and database availability."""

    model_config = ConfigDict(frozen=True)

    status: Literal["ok"]
    database: Literal["connected"]
