import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import cache, models  # noqa: F401                  # load models so Base knows the tables
from app.database import Base, get_db
from app.main import app
from app.routers import drivers as drivers_router

# ---------- fake DB: SQLite in memory ----------
test_engine = create_engine(
    "sqlite://",  # no file → lives in memory only
    connect_args={"check_same_thread": False},  # SQLite + FastAPI need this
    poolclass=StaticPool,  # keep ONE connection, so the memory DB isn't lost
)
TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


# ---------- fake Redis: just a dict ----------
class FakeRedis:
    def __init__(self):
        self.store = {}  # key → value

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value, ex=None):  # ex (expiry) ignored in tests
        self.store[key] = value

    def delete(self, key):
        self.store.pop(key, None)

    def scan_iter(self, pattern):  # "mini_dms:drivers:list:*" → keys starting with the prefix
        prefix = pattern.rstrip("*")
        return [k for k in list(self.store) if k.startswith(prefix)]


# ---------- fake Celery task: remembers calls, runs nothing ----------
class FakeTask:
    def __init__(self):
        self.calls = []

    def delay(self, *args):
        self.calls.append(args)  # e.g. [(1,)] = delay(1) was called


@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=test_engine)  # fresh empty tables for THIS test
    db = TestSessionLocal()
    yield db  # ← the test runs here
    db.close()
    Base.metadata.drop_all(bind=test_engine)  # throw everything away


@pytest.fixture
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(cache, "redis_client", fake)  # used by clear_drivers_list_cache
    monkeypatch.setattr(drivers_router, "redis_client", fake)  # used by list_drivers
    return fake


@pytest.fixture
def fake_task(monkeypatch):
    fake = FakeTask()
    monkeypatch.setattr(drivers_router, "send_welcome_message", fake)
    return fake


@pytest.fixture
def client(db_session, fake_redis, fake_task):  # asks for the 3 fakes above
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db  # every route now gets the TEST db
    yield TestClient(app)  # a fake browser that calls our API
    app.dependency_overrides.clear()  # undo after the test
