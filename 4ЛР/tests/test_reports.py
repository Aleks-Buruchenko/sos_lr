"""Integration tests for DOCX report generation (isolated SQLite database)."""

from io import BytesIO
from zipfile import ZipFile

from docx import Document


def _create_record(api_client, png_bytes, filename="word.png"):
    response = api_client.post(
        "/api/v1/recognitions",
        files={"image": (filename, png_bytes, "image/png")},
    )
    assert response.status_code == 201
    return response.json()


def test_report_endpoint_returns_valid_docx_with_records(api_client, png_bytes):
    created = _create_record(api_client, png_bytes)
    api_client.patch(
        f"/api/v1/recognitions/{created['id']}",
        json={"corrected_text": "Здравствуйте"},
    )

    response = api_client.get("/api/v1/reports/recognitions")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert "attachment; filename=\"recognitions_report_" in response.headers["content-disposition"]
    assert response.content[:2] == b"PK"
    with ZipFile(BytesIO(response.content)) as archive:
        assert "word/document.xml" in archive.namelist()
    document = Document(BytesIO(response.content))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    table_text = "\n".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    assert "Отчёт по операциям распознавания" in text
    assert "Здравствуйте" in table_text
    assert "word.png" in table_text


def test_report_endpoint_returns_docx_for_empty_database(api_client):
    response = api_client.get("/api/v1/reports/recognitions")

    assert response.status_code == 200
    document = Document(BytesIO(response.content))
    all_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "В базе данных пока нет записей распознавания." in all_text


def test_openapi_documents_report_endpoint(api_client):
    response = api_client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    operation = schema["paths"]["/api/v1/reports/recognitions"]["get"]
    assert operation["summary"] == "Сформировать DOCX-отчёт по операциям распознавания"
    assert "application/vnd.openxmlformats-officedocument.wordprocessingml.document" in operation["responses"]["200"]["content"]
