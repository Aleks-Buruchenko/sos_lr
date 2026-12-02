from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    CHAR,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import FetchedValue

from app.db.base import Base


class Recognition(Base):
    """One operation of recognizing one handwritten Russian word."""

    __tablename__ = "recognitions"
    __table_args__ = (
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="ck_recognitions_confidence_range",
        ),
        CheckConstraint(
            "status IN ('completed', 'failed')",
            name="ck_recognitions_status",
        ),
        Index("ix_recognitions_created_at", "created_at"),
        Index("ix_recognitions_status", "status"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    recognized_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrected_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        server_onupdate=FetchedValue(),
    )

    image: Mapped[RecognitionImage | None] = relationship(
        back_populates="recognition",
        uselist=False,
        cascade="all, delete-orphan",
        single_parent=True,
        passive_deletes=True,
    )


class RecognitionImage(Base):
    """Metadata and storage reference for an uploaded image."""

    __tablename__ = "recognition_images"
    __table_args__ = (
        CheckConstraint(
            "content_type IN ('image/png', 'image/jpeg', 'image/webp')",
            name="ck_recognition_images_content_type",
        ),
        CheckConstraint(
            "file_size_bytes > 0",
            name="ck_recognition_images_file_size_positive",
        ),
        CheckConstraint(
            "sha256 IS NULL OR sha256 ~ '^[0-9a-f]{64}$'",
            name="ck_recognition_images_sha256_format",
        ),
    )

    # The primary key is simultaneously a foreign key. Therefore, one
    # recognition can have at most one image metadata record.
    recognition_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("recognitions.id", ondelete="CASCADE"),
        primary_key=True,
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str | None] = mapped_column(CHAR(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    recognition: Mapped[Recognition] = relationship(back_populates="image")
