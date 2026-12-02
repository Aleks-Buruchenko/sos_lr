"""DOCX report rendering. This module has no database or HTTP dependencies."""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from typing import Iterable, Any

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


def _shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shade = OxmlElement("w:shd")
    shade.set(qn("w:fill"), fill)
    tc_pr.append(shade)


def _set_cell_text(cell, value: str, *, bold: bool = False, color: str | None = None) -> None:
    cell.text = str(value)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for paragraph in cell.paragraphs:
        paragraph.paragraph_format.space_after = Pt(0)
        for run in paragraph.runs:
            run.font.name = "Arial"
            run.font.size = Pt(8)
            run.bold = bold
            if color:
                run.font.color.rgb = RGBColor.from_string(color)


def _format_datetime(value: Any) -> str:
    if value is None:
        return "—"
    if getattr(value, "tzinfo", None) is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value.strftime("%d.%m.%Y %H:%M:%S")


def generate_recognitions_report(
    records: Iterable[Any], *, source_note: str | None = None
) -> bytes:
    """Build a DOCX report from Recognition ORM objects and return its bytes."""
    rows = tuple(records)
    completed = sum(1 for item in rows if item.status == "completed")
    failed = sum(1 for item in rows if item.status == "failed")
    confidences = [float(item.confidence) for item in rows if item.confidence is not None]
    average_confidence = sum(confidences) / len(confidences) if confidences else None

    document = Document()
    section = document.sections[0]
    section.top_margin = Cm(1.7)
    section.bottom_margin = Cm(1.7)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(9)
    normal.paragraph_format.space_after = Pt(4)

    title = document.add_heading("Отчёт по операциям распознавания", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = document.add_paragraph("Сервис распознавания рукописных слов")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    stamp = document.add_paragraph(f"Дата формирования: {datetime.now().astimezone().strftime('%d.%m.%Y %H:%M:%S %Z')}")
    stamp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if source_note:
        note = document.add_paragraph(source_note)
        note.alignment = WD_ALIGN_PARAGRAPH.CENTER

    document.add_heading("1. Сводная информация", level=1)
    summary = document.add_table(rows=0, cols=2)
    summary.style = "Table Grid"
    summary.alignment = WD_TABLE_ALIGNMENT.CENTER
    average_text = f"{average_confidence:.4f}" if average_confidence is not None else "нет данных"
    summary_rows = (
        ("Показатель", "Значение"),
        ("Всего операций", str(len(rows))),
        ("Успешные операции", str(completed)),
        ("Операции с ошибкой", str(failed)),
        ("Средняя уверенность", average_text),
    )
    for index, (left, right) in enumerate(summary_rows):
        cells = summary.add_row().cells
        _set_cell_text(cells[0], left, bold=index == 0, color="FFFFFF" if index == 0 else None)
        _set_cell_text(cells[1], right, bold=index == 0, color="FFFFFF" if index == 0 else None)
        if index == 0:
            _shade(cells[0], "315A7D")
            _shade(cells[1], "315A7D")

    document.add_heading("2. Перечень операций", level=1)
    if not rows:
        document.add_paragraph("В базе данных пока нет записей распознавания.")
    else:
        table = document.add_table(rows=1, cols=7)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        headers = ("ID", "Исходный текст", "Исправленный текст", "Статус", "Уверенность", "Файл", "Создано")
        for cell, label in zip(table.rows[0].cells, headers):
            _set_cell_text(cell, label, bold=True, color="FFFFFF")
            _shade(cell, "315A7D")
        header_props = table.rows[0]._tr.get_or_add_trPr()
        repeat = OxmlElement("w:tblHeader")
        repeat.set(qn("w:val"), "true")
        header_props.append(repeat)

        for item in rows:
            image = getattr(item, "image", None)
            confidence = "—" if item.confidence is None else f"{float(item.confidence):.4f}"
            values = (
                str(item.id),
                item.recognized_text or "—",
                item.corrected_text or "—",
                {"completed": "Завершено", "failed": "Ошибка"}.get(str(item.status), str(item.status)),
                confidence,
                image.file_name if image is not None else "—",
                _format_datetime(item.created_at),
            )
            cells = table.add_row().cells
            for cell, value in zip(cells, values):
                _set_cell_text(cell, value)

    document.add_heading("3. Примечание", level=1)
    document.add_paragraph(
        "Отчёт содержит фактические значения, сохранённые в базе данных. "
        "Генератор не выполняет распознавание изображения и не подменяет отсутствующие "
        "результаты OCR вымышленными значениями. Если OCR-модуль не подключён, "
        "поля исходного текста и уверенности остаются пустыми."
    )

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Сервис распознавания рукописных слов · Лабораторная работа № 4")

    output = BytesIO()
    document.save(output)
    return output.getvalue()
