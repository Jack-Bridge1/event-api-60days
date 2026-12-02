import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import cache
import main
from db import Base, get_db


class FakeRedis:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value, *, ex):
        self.data[key] = value

    def delete(self, key):
        self.data.pop(key, None)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(cache, "redis_client", FakeRedis())
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    def get_test_db():
        with Session(engine) as session:
            yield session

    monkeypatch.setitem(main.app.dependency_overrides, get_db, get_test_db)
    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        engine.dispose()


@pytest.fixture(autouse=True)
def isolate_external_services(monkeypatch):
    class FakeTask:
        id = "test-task-id"

    monkeypatch.setattr(
        main.record_recent_event_job,
        "delay",
        lambda *args, **kwargs: FakeTask(),
    )
