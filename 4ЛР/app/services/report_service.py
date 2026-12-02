"""Application service for report generation."""

from sqlalchemy.orm import Session

from app.repositories import recognition_repository
from app.services.report_generator import generate_recognitions_report


def create_recognitions_report(session: Session) -> bytes:
    """Load persisted recognition records through DAO and render a DOCX report."""
    records = recognition_repository.get_all_for_report(session)
    return generate_recognitions_report(records)
