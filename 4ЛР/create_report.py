from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Отчет_ЛР3_REST_сервис.docx"

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2)
sec.bottom_margin = Cm(2)
sec.left_margin = Cm(3)
sec.right_margin = Cm(1.5)

# Base typography and spacing.
styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(14)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.first_line_indent = Cm(1.25)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(0)

for name in ["Heading 1", "Heading 2", "Heading 3"]:
    st = styles[name]
    st.font.name = "Times New Roman"
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.font.bold = True
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.paragraph_format.keep_with_next = True
    st.paragraph_format.first_line_indent = Cm(0)
    st.paragraph_format.line_spacing = 1.15
styles["Heading 1"].font.size = Pt(14)
styles["Heading 1"].paragraph_format.space_before = Pt(12)
styles["Heading 1"].paragraph_format.space_after = Pt(6)
styles["Heading 2"].font.size = Pt(14)
styles["Heading 2"].paragraph_format.space_before = Pt(8)
styles["Heading 2"].paragraph_format.space_after = Pt(4)

# Code style.
if "CodeBlock" not in styles:
    code_style = styles.add_style("CodeBlock", 1)
else:
    code_style = styles["CodeBlock"]
code_style.font.name = "Consolas"
code_style.font.size = Pt(8.0)
code_style._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
code_style.paragraph_format.left_indent = Cm(0.35)
code_style.paragraph_format.right_indent = Cm(0.2)
code_style.paragraph_format.first_line_indent = Cm(0)
code_style.paragraph_format.line_spacing = 1.0
code_style.paragraph_format.space_after = Pt(0)

# Footer page numbering.
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = footer.add_run()
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
r._r.addnext(fld)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, start=90, bottom=80, end=90):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement('w:tcMar')
        tcPr.append(tcMar)
    for m, v in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = tcMar.find(qn(f'w:{m}'))
        if node is None:
            node = OxmlElement(f'w:{m}')
            tcMar.append(node)
        node.set(qn('w:w'), str(v))
        node.set(qn('w:type'), 'dxa')


def set_repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement('w:tblHeader')
    tblHeader.set(qn('w:val'), 'true')
    trPr.append(tblHeader)


def add_body(text, bold_prefix=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix and text.startswith(bold_prefix):
        p.add_run(bold_prefix).bold = True
        p.add_run(text[len(bold_prefix):])
    else:
        p.add_run(text)
    return p


def add_bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(1.25)
    p.paragraph_format.first_line_indent = Cm(-0.45)
    p.paragraph_format.line_spacing = 1.25
    p.add_run(text)
    return p


def add_code(text):
    for line in text.rstrip("\n").split("\n"):
        p = doc.add_paragraph(style="CodeBlock")
        p.paragraph_format.keep_together = True
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "F2F2F2")
        pPr.append(shd)
        p.add_run(line if line else " ")


def add_caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    return p


def add_placeholder(title, instructions, height=2.1):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell = t.cell(0, 0)
    cell.width = Cm(16.0)
    cell.height = Cm(height)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_shading(cell, "F3F3F3")
    set_cell_margins(cell, 150, 150, 150, 150)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(title + "\n")
    r.bold = True
    r.font.size = Pt(12)
    r2 = p.add_run(instructions)
    r2.font.size = Pt(10)
    return t

# Title page.
for txt, size, bold in [
    ("МИНОБРНАУКИ РОССИИ", 12, False),
    ("Федеральное государственное бюджетное образовательное учреждение высшего образования", 11, False),
    ("НИЖЕГОРОДСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ", 12, True),
    ("УНИВЕРСИТЕТ им. Р.Е.АЛЕКСЕЕВА", 12, True),
]:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(txt)
    r.font.name = "Times New Roman"; r.font.size = Pt(size); r.bold = bold

for _ in range(2): doc.add_paragraph()
for txt in ["Институт радиоэлектроники и информационных технологий", "Кафедра «Вычислительные системы и технологии»"]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.line_spacing = 1.0
    p.add_run(txt).font.size = Pt(12)

for _ in range(3): doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0)
r = p.add_run("ОТЧЁТ"); r.bold = True; r.font.size = Pt(18)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0)
p.add_run("по лабораторной работе № 3").font.size = Pt(14)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0)
p.add_run("по дисциплине").font.size = Pt(14)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0)
r = p.add_run("Сервис-ориентированные системы"); r.bold = True; r.font.size = Pt(14)

for _ in range(3): doc.add_paragraph()
for title, detail in [
    ("РУКОВОДИТЕЛЬ:", "________________            Мишанов Ф.А."),
    ("СТУДЕНТ:", "________________            Бурученко А.Д."),
]:
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.line_spacing = 1.0
    p.add_run(title).bold = True
    p2 = doc.add_paragraph(); p2.paragraph_format.first_line_indent = Cm(0); p2.paragraph_format.line_spacing = 1.0
    p2.add_run(detail)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT; p.paragraph_format.first_line_indent = Cm(0)
p.add_run("23-ПО-2")
for _ in range(2): doc.add_paragraph()
p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.line_spacing = 1.0
p.add_run("Работа защищена «___» ____________")
p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.line_spacing = 1.0
p.add_run("С оценкой ________________________")
for _ in range(2): doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0)
p.add_run("Нижний Новгород 2026")

doc.add_page_break()

# Section 1.
doc.add_heading("1. Краткое описание разрабатываемого сервиса", level=1)
add_body("Тема работы: «Разработка приложения для распознавания рукописных слов на русском языке». В лабораторной работе реализуется REST-сервис для доступа к базе данных handwriting_db, спроектированной и созданной в лабораторной работе № 2.")
add_body("Сервис предоставляет HTTP-интерфейс для создания записи операции распознавания на основе загруженного изображения, просмотра списка операций, получения отдельной записи по идентификатору, сохранения пользовательской корректировки текста и удаления записи. Для хранения результатов используются таблица recognitions и связанная с ней таблица recognition_images.")
add_body("В рамках данной лабораторной работы реализуется слой REST-доступа к данным. Алгоритм распознавания изображения или нейросетевая модель не подключаются. Поэтому после загрузки изображения сервис сохраняет файл и его метаданные, а запись получает статус failed с пояснением об отсутствии OCR-модуля. Такой подход позволяет проверять операции API и работу с БД, не выдавая тестовый результат за настоящее распознавание.")

# Section 2.
doc.add_heading("2. Диаграмма базы данных", level=1)
add_body("Структура базы данных повторно используется из лабораторной работы № 2. Таблица recognitions хранит запись операции распознавания, а recognition_images — метаданные загруженного изображения. Поле recognition_images.recognition_id является первичным ключом и одновременно внешним ключом на recognitions.id, что обеспечивает отношение один-к-одному на уровне ограничения БД (у одной операции может быть не более одной записи изображения).")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0)
p.add_run().add_picture(str(ROOT / "docs" / "er_diagram.png"), width=Cm(16.0))
add_caption("Рисунок 1 — Диаграмма базы данных сервиса распознавания рукописных слов.")

# Section 3.
doc.add_heading("3. Описание слоёв разделения данных", level=1)
add_body("Для разделения ответственности в приложении используется многоуровневая структура: API, Service, Repository (DAO), Schemas и DB. HTTP-маршруты не содержат SQL-запросов, а слой доступа к данным не зависит от HTTP-протокола.")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0)
p.add_run().add_picture(str(ROOT / "docs" / "architecture.png"), width=Cm(13.5))
add_caption("Рисунок 2 — Схема взаимодействия слоёв REST-сервиса.")

doc.add_heading("3.1. API layer", level=2)
add_body("Слой API расположен в app/api/recognitions.py и реализован средствами FastAPI. Он определяет маршруты, HTTP-методы, параметры запросов, типы тел запросов и ответов. Для получения сессии SQLAlchemy используется механизм Depends. Слой API преобразует результат прикладного сценария в HTTP-ответ и передаёт ошибки через обработчики исключений.")

doc.add_heading("3.2. Service layer", level=2)
add_body("Слой сервисов расположен в app/services/recognition_service.py. Он реализует сценарии создания записи из загруженного изображения, получения списка и отдельной записи, изменения исправленного текста и удаления. Здесь координируются операции репозитория, транзакции БД и сохранение бинарного файла. Отсутствие записи по заданному идентификатору преобразуется в RecognitionNotFoundError.")

doc.add_heading("3.3. Repository / DAO", level=2)
add_body("Слой Repository расположен в app/repositories/recognition_repository.py. Он инкапсулирует SQLAlchemy-запросы: создание записи вместе с метаданными изображения, поиск по ID, получение страницы записей с фильтром по статусу, обновление corrected_text и удаление. Сервисный слой использует эти функции, не обращаясь напрямую к SQL.")
add_body("DAO (Data Access Object) — шаблон проектирования, предназначенный для отделения операций доступа к данным от прикладной логики. В данном проекте его роль выполняют функции модуля recognition_repository.py.")

doc.add_heading("3.4. Schemas и DB", level=2)
add_body("Схемы в app/schemas/recognition.py созданы с использованием Pydantic. Они проверяют входные данные и описывают неизменяемые объекты представления, возвращаемые клиенту. Для схем включён параметр frozen=True, запрещающий переназначение полей после создания объекта. Класс RecognitionRead преобразует ORM-объект в структуру ответа, а RecognitionPage описывает страницу списка записей.")
add_body("Слой DB расположен в app/db/. В нём находятся Engine, фабрика сессий SessionLocal и ORM-классы Recognition и RecognitionImage, ранее разработанные в ЛР № 2. В штатной конфигурации сервис подключается к PostgreSQL через переменную окружения DATABASE_URL.")
add_body("Модуль image_storage.py проверяет MIME-тип, сигнатуру и размер изображения, сохраняет бинарный файл в storage/uploads и рассчитывает SHA-256. В PostgreSQL хранится не само бинарное содержимое, а метаданные и путь к файлу. При удалении записи сервис удаляет также соответствующий файл.")
add_body("Чистыми функциями в проекте являются validate_image_content(), normalize_image_filename() и calculate_sha256(): они получают входные значения и возвращают результат проверки или преобразования без изменения внешнего состояния. Операции ввода-вывода с БД и файловой системой отделены в Repository/DAO и модуль хранения файлов.")

doc.add_heading("3.5. Последовательность обработки запроса", level=2)
for item in [
    "Клиент отправляет HTTP-запрос на конечную точку FastAPI.",
    "API проверяет параметры и данные запроса с помощью Pydantic и зависимостей FastAPI.",
    "API вызывает соответствующий сценарий сервисного слоя.",
    "Service обращается к Repository/DAO для выполнения операции с ORM-сущностями.",
    "Repository выполняет запросы к PostgreSQL через SQLAlchemy.",
    "Результат преобразуется в неизменяемую Pydantic-схему и возвращается клиенту в формате JSON.",
]:
    add_bullet(item)

# Section 4.
doc.add_heading("4. Описание разработанных точек доступа к сервису", level=1)
add_body("Базовый префикс маршрутов — /api/v1. Для ресурса recognitions реализованы пять операций, покрывающих создание, получение списка, получение отдельной записи, обновление и удаление.")

table = doc.add_table(rows=1, cols=4)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.style = "Table Grid"
headers = ["Метод", "Конечная точка", "Назначение", "Успешный ответ"]
for c, text in zip(table.rows[0].cells, headers):
    c.text = text; set_cell_shading(c, "D9E2F3"); set_cell_margins(c)
    for p in c.paragraphs:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.line_spacing=1.0
        for r in p.runs: r.bold=True; r.font.name="Times New Roman"; r.font.size=Pt(10)
set_repeat_table_header(table.rows[0])
rows = [
    ("POST", "/api/v1/recognitions", "Загрузка изображения и создание записи", "201 Created"),
    ("GET", "/api/v1/recognitions", "Получение списка с пагинацией и фильтром", "200 OK"),
    ("GET", "/api/v1/recognitions/{recognition_id}", "Получение записи по ID", "200 OK"),
    ("PATCH", "/api/v1/recognitions/{recognition_id}", "Изменение corrected_text", "200 OK"),
    ("DELETE", "/api/v1/recognitions/{recognition_id}", "Удаление записи и файла изображения", "204 No Content"),
]
for row in rows:
    cells = table.add_row().cells
    for c, text in zip(cells, row):
        c.text = text; set_cell_margins(c)
        for p in c.paragraphs:
            p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.line_spacing=1.0
            for r in p.runs: r.font.name="Times New Roman"; r.font.size=Pt(9)


doc.add_heading("4.1. Создание записи распознавания", level=2)
add_body("POST /api/v1/recognitions принимает изображение в поле image в формате multipart/form-data. Допустимые типы — image/png, image/jpeg и image/webp; максимальный размер файла — 10 МБ. После проверки файл сохраняется в каталоге storage/uploads, а в таблицу recognition_images добавляются имя файла, MIME-тип, путь, размер и контрольная сумма SHA-256. Одновременно создаётся запись в recognitions.")
add_body("Поскольку OCR-модель в ЛР № 3 не реализуется, новая запись получает статус failed и пояснение в error_message. При успешном сохранении файла и записи сервер возвращает HTTP 201 и объект Recognition.")

doc.add_heading("4.2. Получение списка и отдельной записи", level=2)
add_body("GET /api/v1/recognitions возвращает объект RecognitionPage с массивом items, общим количеством записей total и параметрами offset и limit. Параметр status позволяет отфильтровать записи по значениям completed или failed. Значение limit ограничено диапазоном от 1 до 100.")
add_body("GET /api/v1/recognitions/{recognition_id} возвращает одну запись по первичному ключу. Если запись отсутствует, сервис возвращает HTTP 404 Not Found.")

doc.add_heading("4.3. Обновление записи", level=2)
add_body("PATCH /api/v1/recognitions/{recognition_id} принимает JSON-объект с полем corrected_text. При обновлении первоначальное значение recognized_text не перезаписывается. Это позволяет сохранить исходный результат алгоритма отдельно от пользовательской корректировки.")

doc.add_heading("4.4. Удаление записи", level=2)
add_body("DELETE /api/v1/recognitions/{recognition_id} удаляет запись распознавания и связанную запись метаданных изображения. После успешного удаления бинарный файл также удаляется из локального хранилища. При успешной операции сервер возвращает HTTP 204 No Content.")

doc.add_heading("4.5. Проверка ошибок", level=2)
for item in [
    "400 Bad Request — передан пустой файл.",
    "404 Not Found — запись с указанным идентификатором отсутствует.",
    "413 Payload Too Large — размер изображения превышает 10 МБ.",
    "415 Unsupported Media Type — формат или сигнатура файла не поддерживаются.",
    "422 Unprocessable Entity — входные параметры не прошли проверку.",
]: add_bullet(item)

# Section 5 with clear local screenshot insertion points.
doc.add_heading("5. Скриншоты работы сервиса", level=1)
add_body("После запуска приложения с базой PostgreSQL из лабораторной работы № 2 необходимо зафиксировать проверку REST-сервиса. Скриншоты должны быть сделаны в локальном окружении, в котором переменная DATABASE_URL указывает на handwriting_db.")
add_placeholder("МЕСТО ДЛЯ СКРИНШОТА № 1", "Вставить результат GET /health: status = ok, database = connected.", 2.0)
add_caption("Рисунок 3 — Проверка доступности REST-сервиса и подключения к базе данных.")
add_placeholder("МЕСТО ДЛЯ СКРИНШОТА № 2", "Вставить ответ GET /api/v1/recognitions или результат проверки CRUD в Swagger UI.", 2.0)
add_caption("Рисунок 4 — Проверка выполнения операций REST-сервиса.")

# Section 6 OpenAPI.
doc.add_heading("6. Документирование API согласно OpenAPI 3.0", level=1)
add_body("Документация API формируется из исходного кода приложения по подходу Code First. FastAPI использует описания маршрутов, аннотации типов и Pydantic-схемы для генерации спецификации OpenAPI. В проекте зафиксирована версия OpenAPI 3.0.3.")
add_body("Интерактивная документация Swagger UI доступна по адресу http://127.0.0.1:8080/docs, документация ReDoc — по адресу http://127.0.0.1:8080/redoc. Машиночитаемая спецификация доступна по адресу http://127.0.0.1:8080/openapi.json. В корне проекта также приложены экспортированные файлы openapi.json и openapi.yaml.")
add_body("В спецификации описаны методы POST, GET, PATCH и DELETE, параметры пагинации и фильтрации, форматы multipart/form-data и application/json, схемы ответов и основные коды ошибок. Общие структуры ответов вынесены в Components / Schemas и повторно используются через ссылки $ref.")
add_placeholder("МЕСТО ДЛЯ СКРИНШОТА № 3", "Вставить Swagger UI (/docs) с раскрытым списком конечных точек и схемами запросов/ответов.", 2.5)
add_caption("Рисунок 5 — Документация REST API в Swagger UI.")

# Section 7 OpenAPI excerpts.
doc.add_heading("7. Основные элементы спецификации OpenAPI", level=1)
add_body("В корневом объекте спецификации указаны версия OpenAPI 3.0.3, название сервиса, описание и версия API. Конечные точки описаны в объекте Paths, а модели ответов — в Components / Schemas.")
add_code('''openapi: 3.0.3
info:
  title: Сервис распознавания рукописных слов
  version: 1.0.0
paths:
  /api/v1/recognitions:
    post:   # загрузка изображения и создание записи
    get:    # получение списка записей
  /api/v1/recognitions/{recognition_id}:
    get:    # получение записи по ID
    patch:  # обновление исправленного текста
    delete: # удаление записи''')

# Section 8 only endpoint listing.
doc.add_page_break()
doc.add_heading("8. Листинг реализации конечных точек", level=1)
add_body("Ниже приведён листинг маршрутов FastAPI. Сервисная логика, DAO и модели данных находятся в отдельных модулях проекта и в листинг конечных точек не включаются.")
endpoint_listing = '''@router.post("", response_model=RecognitionRead, status_code=201)
async def create_recognition(image: UploadFile = File(...), session: Session = Depends(get_session)):
    content = await image.read(MAX_IMAGE_SIZE_BYTES + 1)
    try:
        return recognition_service.create_recognition_from_image(session, filename=image.filename, content_type=image.content_type, content=content)
    finally:
        await image.close()
@router.get("", response_model=RecognitionPage)
def list_recognitions(session: Session = Depends(get_session), offset: int = 0, limit: int = 20, status: str | None = None):
    records, total = recognition_service.list_recognitions(session, offset=offset, limit=limit, status=status)
    return RecognitionPage(items=tuple(records), total=total, offset=offset, limit=limit)
@router.get("/{recognition_id}", response_model=RecognitionRead)
def get_recognition(recognition_id: int, session: Session = Depends(get_session)): return recognition_service.get_recognition(session, recognition_id)
@router.patch("/{recognition_id}", response_model=RecognitionRead)
def update_recognition(recognition_id: int, payload: RecognitionUpdate, session: Session = Depends(get_session)): return recognition_service.update_recognition(session, recognition_id, payload)
@router.delete("/{recognition_id}", status_code=204)
def delete_recognition(recognition_id: int, session: Session = Depends(get_session)):
    recognition_service.delete_recognition(session, recognition_id)
    return Response(status_code=204)'''
add_code(endpoint_listing)

# Conclusion.
doc.add_heading("9. Вывод", level=1)
add_body("В ходе лабораторной работы разработан REST-сервис на FastAPI для доступа к базе данных handwriting_db из ЛР № 2. Реализованы создание записи по загруженному изображению, получение списка и отдельной записи, изменение corrected_text и удаление. Бинарные файлы хранятся отдельно, а метаданные — в PostgreSQL.")
add_body("Для разделения ответственности выделены API-, Service- и Repository/DAO-слои. Pydantic-схемы проверяют входные данные и описывают неизменяемые ответы, SQLAlchemy обеспечивает доступ к БД. Документация формируется по Code First и экспортируется в OpenAPI 3.0.3. Подготовлены исходный код, автоматические CRUD-тесты и инструкции запуска.")

# Small source note.
p = doc.add_paragraph()
p.paragraph_format.first_line_indent = Cm(0)
p.paragraph_format.space_before = Pt(10)
r = p.add_run("Основание выполнения: методические указания «Сервис-ориентированные системы. Лабораторные работы», лабораторная работа № 3, с. 23–24.")
r.italic = True; r.font.size = Pt(10)

# Keep table rows together and set font in all table content.
for t in doc.tables:
    for row in t.rows:
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.name = "Times New Roman"
                    r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Times New Roman")

doc.core_properties.title = "Отчёт по лабораторной работе № 3 — Разработка и реализация REST-сервиса"
doc.core_properties.subject = "Сервис-ориентированные системы"
doc.core_properties.author = "Бурученко А.Д."
doc.save(OUT)
print(OUT)
