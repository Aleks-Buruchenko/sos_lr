"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from sqlalchemy import text

from app.api.recognitions import router as recognitions_router
from app.api.reports import router as reports_router
from app.db.database import get_session
from app.schemas.recognition import ErrorResponse, HealthResponse
from app.services.recognition_service import RecognitionNotFoundError
from app.services.image_storage import ImageUploadError

app = FastAPI(
    title="Сервис распознавания рукописных слов",
    description=(
        "REST API для управления записями распознавания рукописных слов на русском языке. "
        "Сервис предоставляет CRUD-операции над данными PostgreSQL."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.include_router(recognitions_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")


def _convert_nullable_schemas_to_openapi_30(value):
    """Convert JSON Schema null unions emitted by Pydantic to OpenAPI 3.0 nullable fields."""
    if isinstance(value, list):
        return [_convert_nullable_schemas_to_openapi_30(item) for item in value]
    if not isinstance(value, dict):
        return value

    for key, child in list(value.items()):
        value[key] = _convert_nullable_schemas_to_openapi_30(child)

    alternatives = value.get("anyOf")
    if isinstance(alternatives, list) and len(alternatives) == 2:
        non_null = [item for item in alternatives if not (isinstance(item, dict) and item.get("type") == "null")]
        has_null = len(non_null) == 1 and len(non_null) != len(alternatives)
        if has_null:
            schema = non_null[0]
            value.pop("anyOf", None)
            value.update(schema)
            value["nullable"] = True
    return value


def custom_openapi():
    """Generate an OpenAPI 3.0.3 document (including nullable 3.0 syntax)."""
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        )
    app.openapi_schema = _convert_nullable_schemas_to_openapi_30(schema)
    app.openapi_schema["openapi"] = "3.0.3"

    # Swagger UI must receive OpenAPI 3.0's binary format for UploadFile.
    # Locate the POST request schema through the operation's $ref instead of
    # relying on a generated component name that can vary by FastAPI version.
    operation = app.openapi_schema.get("paths", {}).get(
        "/api/v1/recognitions", {}
    ).get("post", {})
    request_body = operation.get("requestBody", {})
    multipart_schema = request_body.get("content", {}).get(
        "multipart/form-data", {}
    ).get("schema", {})
    schema_ref = multipart_schema.get("$ref")
    if schema_ref and schema_ref.startswith("#/components/schemas/"):
        component_name = schema_ref.rsplit("/", 1)[-1]
        request_schema = app.openapi_schema.get("components", {}).get(
            "schemas", {}
        ).get(component_name, {})
        properties = request_schema.get("properties", {})
        if "image" in properties:
            properties["image"] = {
                "type": "string",
                "format": "binary",
                "title": "Image",
                "description": "Изображение одного рукописного слова: PNG, JPEG или WebP.",
            }

    return app.openapi_schema


app.openapi = custom_openapi


@app.exception_handler(RecognitionNotFoundError)
async def recognition_not_found_handler(
    request: Request,
    exc: RecognitionNotFoundError,
) -> JSONResponse:
    return JSONResponse(status_code=404, content=ErrorResponse(detail=str(exc)).model_dump())


@app.exception_handler(ImageUploadError)
async def image_upload_error_handler(request: Request, exc: ImageUploadError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(detail=str(exc)).model_dump(),
    )


@app.get("/health", response_model=HealthResponse, tags=["Служебные"])
def health_check():
    """Check that the application can open a database connection."""
    from app.db.database import SessionLocal

    with SessionLocal() as session:
        session.execute(text("SELECT 1"))
    return HealthResponse(status="ok", database="connected")


@app.get("/", include_in_schema=False)
def root():
    return {
        "service": "Сервис распознавания рукописных слов",
        "version": app.version,
        "docs": "/docs",
        "openapi": "/openapi.json",
    }
