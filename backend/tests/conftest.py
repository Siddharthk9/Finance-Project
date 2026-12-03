"""Shared pytest fixtures for isolated FinPilot AI backend tests."""

import os
from pathlib import Path
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config.settings import get_settings
from app.database.base import Base
from app.database.connection import get_db
from app.main import create_app
from app.utils.seed import seed_default_categories


@pytest.fixture()
def test_env(tmp_path: Path):
    db_file = tmp_path / "test_finpilot.db"
    chroma_dir = tmp_path / "chroma_db"
    upload_dir = tmp_path / "uploads"
    chroma_dir.mkdir(parents=True, exist_ok=True)
    upload_dir.mkdir(parents=True, exist_ok=True)

    os.environ["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    os.environ["CHROMA_PERSIST_DIR"] = str(chroma_dir)
    os.environ["UPLOAD_DIR"] = str(upload_dir)
    os.environ["GEMINI_API_KEY"] = ""
    get_settings.cache_clear()

    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_default_categories(db)
    db.close()

    app = create_app()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal

    engine.dispose()
    get_settings.cache_clear()


@pytest.fixture()
def client(test_env):
    test_client, _ = test_env
    return test_client


def register_and_get_headers(client: TestClient, email: str, name: str = "Test User") -> dict:
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPassword123",
            "currency": "INR",
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
