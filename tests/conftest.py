import os

os.environ["AGENDAFACIL_DB_URL"] = "sqlite://"

from datetime import datetime, timedelta  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.clock import now_local  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_services  # noqa: E402


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    seed_services(session)
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def _day_at(offset_days: int, hour: int, minute: int = 0) -> str:
    day = now_local() + timedelta(days=offset_days)
    return datetime(day.year, day.month, day.day, hour, minute).isoformat()


@pytest.fixture
def tomorrow_at():
    return lambda hour, minute=0: _day_at(1, hour, minute)


@pytest.fixture
def yesterday_at():
    return lambda hour, minute=0: _day_at(-1, hour, minute)


@pytest.fixture
def service_id(client):
    """Retorna o id de um serviço do catálogo pelo nome."""
    services = {s["name"]: s["id"] for s in client.get("/services").json()}
    return lambda name: services[name]
