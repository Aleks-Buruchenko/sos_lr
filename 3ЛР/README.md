# Лабораторная работа № 3 — REST-сервис на FastAPI

Проект реализует REST API для доступа к базе `handwriting_db`, подготовленной в лабораторной работе № 2. Сервис предоставляет CRUD-операции над записями таблицы `recognitions` и возвращает связанные метаданные изображения из `recognition_images`, если такая запись существует.

> Реализован слой REST-доступа к уже спроектированной БД. Модель OCR в этом проекте не запускается: API управляет сохранёнными результатами распознавания. Это не подменяет распознавание заглушкой и не создаёт фиктивные результаты.

## 1. Стек технологий

- Python 3.11+
- FastAPI — HTTP REST API и генерация документации OpenAPI
- PostgreSQL — существующая БД из ЛР № 2
- SQLAlchemy 2.x — ORM и сессии БД
- Pydantic 2 — валидация запросов и неизменяемые модели ответов
- Uvicorn — ASGI-сервер
- pytest + HTTPX — автоматическая проверка CRUD-маршрутов

## 2. Структура проекта

```text
lr3_rest_service/
├── app/
│   ├── api/                  # HTTP-маршруты FastAPI
│   ├── db/                   # Engine, сессии, ORM-модели из ЛР № 2
│   ├── repositories/         # DAO: SQL-запросы к PostgreSQL
│   ├── schemas/              # Pydantic-модели запросов и ответов
│   ├── services/             # сценарии и бизнес-правила
│   └── main.py               # создание FastAPI-приложения
├── docs/                     # ER-диаграмма из ЛР № 2
├── scripts/export_openapi.py # экспорт OpenAPI JSON/YAML
├── tests/                    # интеграционные тесты HTTP API
├── storage/uploads/          # локальное хранилище загруженных изображений
├── .env.example
├── openapi.json
├── openapi.yaml
├── requests.http
└── requirements.txt
```

## 3. Подключение к PostgreSQL из ЛР № 2

1. Убедитесь, что Docker Desktop запущен.
2. В отдельном Terminal перейдите в папку и запустите существующий контейнер БД:

```bash
docker compose up -d
docker compose ps
```

3. Создайте виртуальное окружение и установите зависимости:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

4. Создайте конфигурацию подключения:

```bash
cp .env.example .env
```

В `.env` для запуска приложения используется строка:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/handwriting_db
```

## 4. Запуск REST-сервиса

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

Проверочные адреса:

- `http://127.0.0.1:8080/health` — проверка подключения к БД;
- `http://127.0.0.1:8080/docs` — Swagger UI;
- `http://127.0.0.1:8080/redoc` — ReDoc;
- `http://127.0.0.1:8080/openapi.json` — спецификация OpenAPI 3.0.3.

Остановить сервер можно сочетанием `Ctrl + C`.

## 5. Конечные точки API

Все основные маршруты имеют префикс `/api/v1`.

| Метод | URL | Назначение | Успешный ответ |
|---|---|---|---|
| POST | `/recognitions` | Загрузить изображение и создать запись распознавания | 201 Created |
| GET | `/recognitions` | Получить список с пагинацией и фильтром статуса | 200 OK |
| GET | `/recognitions/{recognition_id}` | Получить одну запись по ID | 200 OK |
| PATCH | `/recognitions/{recognition_id}` | Обновить исправленный текст | 200 OK |
| DELETE | `/recognitions/{recognition_id}` | Удалить запись | 204 No Content |

