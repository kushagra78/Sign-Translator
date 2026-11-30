"""
Pytest fixtures for SignBridge AI backend unit, ML, DB, and API tests.
"""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app import create_app  # noqa: E402
from config import TestConfig  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    db_file = tmp_path / "test_signbridge.db"

    class LocalTestConfig(TestConfig):
        DATABASE_PATH = str(db_file)

    flask_app = create_app(LocalTestConfig)
    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def student_token(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "student@signbridge.ai", "password": "Student@123"},
    )
    assert res.status_code == 200
    return res.get_json()["token"]


@pytest.fixture()
def admin_token(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "admin@signbridge.ai", "password": "Admin@123"},
    )
    assert res.status_code == 200
    return res.get_json()["token"]
