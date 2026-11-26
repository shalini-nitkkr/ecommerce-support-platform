"""Test fixtures. Uses an in-memory SQLite database (no Postgres needed) and the seeded demo data."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("JWT_SECRET", "test-secret-not-for-production-0123456789")
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["AI_MODE"] = "mock"
os.environ["OPENAI_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import Order, User
from app.security import passwords
from app.seed import run_seed

passwords._pwd.update(bcrypt__rounds=4)  # fast hashing in tests only


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        run_seed(db)
    yield


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


def login(client: TestClient, email: str, password: str = "Customer@123") -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def aarav(client):
    return login(client, "aarav@example.com")


@pytest.fixture
def priya(client):
    return login(client, "priya@example.com")


@pytest.fixture
def support(client):
    return login(client, "support@example.com", "Support@123")


@pytest.fixture
def admin(client):
    return login(client, "admin@example.com", "Admin@123")


def order_id(db, item_name: str) -> int:
    return db.execute(select(Order.id).where(Order.item_name == item_name)).scalar_one()


def new_ticket(client, headers, order=None) -> int:
    body = {"category": "REFUND", "subject": "Need help", "description": "I need help with a refund"}
    if order:
        body["order_id"] = order
    r = client.post("/api/tickets", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def chat(client, headers, ticket_id, text):
    r = client.post(f"/api/tickets/{ticket_id}/chat", json={"message": text}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()
