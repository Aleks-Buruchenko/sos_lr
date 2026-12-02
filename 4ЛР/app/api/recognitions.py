"""REST endpoints for recognition records."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.schemas.recognition import (
    ErrorResponse,
    RecognitionPage,
    RecognitionRead,
    RecognitionStatus,
    RecognitionUpdate,
)
from app.services import recognition_service
from app.services.image_storage import ImageUploadError, MAX_IMAGE_SIZE_BYTES

router = APIRouter(prefix="/recognitions", tags=["Распознавания"])
SessionDependency = Annotated[Session, Depends(get_session)]


@router.post(
    "",
    response_model=RecognitionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать распознавание по загруженному изображению",
    description=(
        "Сохраняет файл и его метаданные, создаёт запись в БД. "
        "В рамках ЛР № 3 OCR-модель не запускается, поэтому исходный статус записи — failed."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Пустой файл."},
        413: {"model": ErrorResponse, "description": "Размер файла превышает 10 МБ."},
        415: {"model": ErrorResponse, "description": "Неподдерживаемый тип или содержимое файла."},
    },
)
async def create_recognition(
    image: Annotated[UploadFile, File(description="Изображение одного рукописного слова: PNG, JPEG или WebP.")],
    session: SessionDependency,
):
    content = await image.read(MAX_IMAGE_SIZE_BYTES + 1)
    try:
        return recognition_service.create_recognition_from_image(
            session,
            filename=image.filename,
            content_type=image.content_type,
            content=content,
        )
    except ImageUploadError:
        raise
    finally:
        await image.close()


@router.get(
    "",
    response_model=RecognitionPage,
    summary="Получить список распознаваний",
)
def list_recognitions(
    session: SessionDependency,
    offset: Annotated[int, Query(ge=0, description="Количество пропускаемых записей.")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Максимум записей в ответе.")] = 20,
    status_filter: Annotated[
        RecognitionStatus | None,
        Query(alias="status", description="Необязательный фильтр по статусу."),
    ] = None,
):
    records, total = recognition_service.list_recognitions(
        session,
        offset=offset,
        limit=limit,
        status=status_filter,
    )
    return RecognitionPage(items=tuple(records), total=total, offset=offset, limit=limit)


@router.get(
    "/{recognition_id}",
    response_model=RecognitionRead,
    summary="Получить распознавание по идентификатору",
    responses={404: {"model": ErrorResponse, "description": "Запись не найдена."}},
)
def get_recognition(recognition_id: int, session: SessionDependency):
    return recognition_service.get_recognition(session, recognition_id)


@router.patch(
    "/{recognition_id}",
    response_model=RecognitionRead,
    summary="Обновить исправленный текст",
    responses={
        404: {"model": ErrorResponse, "description": "Запись не найдена."},
        422: {"description": "Ошибка проверки входных данных."},
    },
)
def update_recognition(
    recognition_id: int,
    payload: RecognitionUpdate,
    session: SessionDependency,
):
    return recognition_service.update_recognition(session, recognition_id, payload)


@router.delete(
    "/{recognition_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить запись распознавания",
    responses={404: {"model": ErrorResponse, "description": "Запись не найдена."}},
)
def delete_recognition(recognition_id: int, session: SessionDependency) -> Response:
    recognition_service.delete_recognition(session, recognition_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
