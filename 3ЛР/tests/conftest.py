"""Isolated SQLite test database; PostgreSQL is used by the actual project config."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

from sqlalchemy import BigInteger, CheckConstraint, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient


@compiles(BigInteger, "sqlite")
def compile_bigint_for_sqlite(type_, compiler, **kw):
    return "INTEGER"


@compiles(CheckConstraint, "sqlite")
def compile_check_for_sqlite(constraint, compiler, **kw):
    if constraint.name == "ck_recognition_images_sha256_format":
        return "CONSTRAINT ck_recognition_images_sha256_format CHECK (1=1)"
    return compiler.visit_check_constraint(constraint, **kw)


from app.db.base import Base
from app.db.database import get_session
from app.main import app
from app.services import image_storage

engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base.metadata.create_all(bind=engine)


def override_get_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


app.dependency_overrides[get_session] = override_get_session
client = TestClient(app)


import pytest


@pytest.fixture(autouse=True)
def clean_database(tmp_path, monkeypatch):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(image_storage, "UPLOAD_DIR", tmp_path / "uploads")
    yield


@pytest.fixture
def api_client():
    return client


@pytest.fixture
def png_bytes():
    # Valid 1 x 1 PNG image.
    import base64

    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/r9sAAAAASUVORK5CYII="
    )
