"""HTTP endpoints for downloadable reports."""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.services.report_service import create_recognitions_report

router = APIRouter(prefix="/reports", tags=["Отчёты"])
SessionDependency = Annotated[Session, Depends(get_session)]
DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.get(
    "/recognitions",
    summary="Сформировать DOCX-отчёт по операциям распознавания",
    description=(
        "Формирует документ DOCX по данным таблицы recognitions и связанным "
        "метаданным изображений. Отчёт включает сводные показатели и перечень операций."
    ),
    responses={
        200: {
            "description": "Сформированный файл DOCX.",
            "content": {DOCX_MEDIA_TYPE: {"schema": {"type": "string", "format": "binary"}}},
        }
    },
    response_class=Response,
)
def download_recognitions_report(session: SessionDependency) -> Response:
    content = create_recognitions_report(session)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"recognitions_report_{timestamp}.docx"
    return Response(
        content=content,
        media_type=DOCX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
