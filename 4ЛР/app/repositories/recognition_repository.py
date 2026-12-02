"""DAO functions: the only layer that directly builds SQLAlchemy queries."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Recognition, RecognitionImage
from app.schemas.recognition import RecognitionStatus


def create_with_image(
    session: Session,
    *,
    image: RecognitionImage,
    status: RecognitionStatus = "failed",
    error_message: str | None = None,
) -> Recognition:
    record = Recognition(
        recognized_text=None,
        corrected_text=None,
        confidence=None,
        status=status,
        error_message=error_message,
        image=image,
    )
    session.add(record)
    session.flush()
    return record


def get_by_id(session: Session, recognition_id: int) -> Recognition | None:
    statement = (
        select(Recognition)
        .options(selectinload(Recognition.image))
        .where(Recognition.id == recognition_id)
    )
    return session.scalar(statement)


def get_page(
    session: Session,
    *,
    offset: int,
    limit: int,
    status: RecognitionStatus | None = None,
) -> tuple[list[Recognition], int]:
    statement = select(Recognition).options(selectinload(Recognition.image))
    count_statement = select(func.count(Recognition.id))

    if status is not None:
        statement = statement.where(Recognition.status == status)
        count_statement = count_statement.where(Recognition.status == status)

    statement = (
        statement.order_by(Recognition.created_at.desc(), Recognition.id.desc())
        .offset(offset)
        .limit(limit)
    )
    records = list(session.scalars(statement).all())
    total = int(session.scalar(count_statement) or 0)
    return records, total


def update_corrected_text(
    session: Session,
    record: Recognition,
    corrected_text: str,
) -> Recognition:
    record.corrected_text = corrected_text
    session.flush()
    return record


def delete(session: Session, record: Recognition) -> None:
    session.delete(record)
    session.flush()


def get_all_for_report(session: Session) -> list[Recognition]:
    """Return all records with image metadata, ordered newest first, for reporting."""
    statement = (
        select(Recognition)
        .options(selectinload(Recognition.image))
        .order_by(Recognition.created_at.desc(), Recognition.id.desc())
    )
    return list(session.scalars(statement).all())
