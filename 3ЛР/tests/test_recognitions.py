"""CRUD integration tests for the HTTP API (isolated SQLite test database)."""


def test_create_get_list_update_delete_recognition(api_client, png_bytes):
    created = api_client.post(
        "/api/v1/recognitions",
        files={"image": ("word.png", png_bytes, "image/png")},
    )
    assert created.status_code == 201
    item = created.json()
    recognition_id = item["id"]
    assert item["status"] == "failed"  # OCR inference is intentionally not part of LR3.
    assert item["image"]["file_name"] == "word.png"
    assert item["image"]["content_type"] == "image/png"
    stored_path = item["image"]["storage_path"]

    listed = api_client.get("/api/v1/recognitions")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == recognition_id

    fetched = api_client.get(f"/api/v1/recognitions/{recognition_id}")
    assert fetched.status_code == 200
    assert fetched.json()["image"]["file_name"] == "word.png"

    updated = api_client.patch(
        f"/api/v1/recognitions/{recognition_id}",
        json={"corrected_text": "Здравствуйте"},
    )
    assert updated.status_code == 200
    assert updated.json()["corrected_text"] == "Здравствуйте"
    assert updated.json()["recognized_text"] is None

    deleted = api_client.delete(f"/api/v1/recognitions/{recognition_id}")
    assert deleted.status_code == 204
    missing = api_client.get(f"/api/v1/recognitions/{recognition_id}")
    assert missing.status_code == 404

    # The binary file is removed together with its database record.
    from pathlib import Path
    assert not Path(stored_path).exists()


def test_status_filter_and_pagination(api_client, png_bytes):
    first = api_client.post(
        "/api/v1/recognitions",
        files={"image": ("first.png", png_bytes, "image/png")},
    )
    second = api_client.post(
        "/api/v1/recognitions",
        files={"image": ("second.png", png_bytes, "image/png")},
    )
    assert first.status_code == 201
    assert second.status_code == 201

    response = api_client.get("/api/v1/recognitions", params={"status": "failed", "limit": 1})
    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["status"] == "failed"


def test_upload_rejects_unsupported_content_type(api_client):
    response = api_client.post(
        "/api/v1/recognitions",
        files={"image": ("word.txt", b"not an image", "text/plain")},
    )
    assert response.status_code == 415


def test_openapi_is_version_30_and_has_crud_paths(api_client):
    response = api_client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["openapi"] == "3.0.3"
    assert "post" in schema["paths"]["/api/v1/recognitions"]
    assert "get" in schema["paths"]["/api/v1/recognitions"]
    assert "patch" in schema["paths"]["/api/v1/recognitions/{recognition_id}"]
    assert "delete" in schema["paths"]["/api/v1/recognitions/{recognition_id}"]


def test_health_check_reports_database_connection(api_client):
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
