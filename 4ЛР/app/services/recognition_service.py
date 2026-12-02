"""Application use cases. Business rules are kept out of HTTP route functions."""

import logging

from sqlalchemy.orm import Session

from app.db.models import RecognitionImage
from app.repositories import recognition_repository as repository
from app.schemas.recognition import RecognitionStatus, RecognitionUpdate
from app.services import image_storage

logger = logging.getLogger(__name__)


class RecognitionNotFoundError(Exception):
    """Raised when a requested recognition record does not exist."""


def create_recognition_from_image(
    session: Session,
    *,
    filename: str | None,
    content_type: str | None,
    content: bytes,
):
    stored = image_storage.store_image(
        filename=filename,
        content_type=content_type,
        content=content,
    )
    image = RecognitionImage(
        file_name=stored.file_name,
        content_type=stored.content_type,
        storage_path=stored.storage_path,
        file_size_bytes=stored.file_size_bytes,
        sha256=stored.sha256,
    )
    try:
        record = repository.create_with_image(
            session,
            image=image,
            status="failed",
            error_message=(
                "Изображение сохранено. Модуль распознавания OCR не подключён в рамках ЛР № 3."
            ),
        )
        session.commit()
        return repository.get_by_id(session, record.id)
    except Exception:
        session.rollback()
        image_storage.remove_image(stored.storage_path)
        raise


def list_recognitions(
    session: Session,
    *,
    offset: int,
    limit: int,
    status: RecognitionStatus | None,
):
    return repository.get_page(session, offset=offset, limit=limit, status=status)


def get_recognition(session: Session, recognition_id: int):
    record = repository.get_by_id(session, recognition_id)
    if record is None:
        raise RecognitionNotFoundError(f"Recognition {recognition_id} was not found")
    return record


def update_recognition(
    session: Session,
    recognition_id: int,
    payload: RecognitionUpdate,
):
    record = get_recognition(session, recognition_id)
    repository.update_corrected_text(session, record, payload.corrected_text)
    session.commit()
    return repository.get_by_id(session, recognition_id)


def delete_recognition(session: Session, recognition_id: int) -> None:
    record = get_recognition(session, recognition_id)
    stored_path = record.image.storage_path if record.image is not None else None
    repository.delete(session, record)
    session.commit()
    try:
        image_storage.remove_image(stored_path)
    except OSError:
        logger.exception("Database row %s was deleted, but the image file could not be removed", recognition_id)
