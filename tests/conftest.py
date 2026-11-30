import os

# باید قبل از import برنامه تنظیم شوند
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-000000000000"
os.environ["ENCRYPTION_KEY"] = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="  # 32 bytes
os.environ["OWNER_EMAIL"] = "owner@test.local"
os.environ["OWNER_INITIAL_PASSWORD"] = "Owner-Test-Pass-123"
os.environ["TELEGRAM_WEBHOOK_SECRET"] = "test-hook-secret"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app, bootstrap_owner  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    bootstrap_owner()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def owner_client(client):
    r = client.post("/api/auth/login", json={"email": "owner@test.local", "password": "Owner-Test-Pass-123"})
    assert r.status_code == 200, r.text
    return client
