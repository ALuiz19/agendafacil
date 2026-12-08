from datetime import datetime, timezone
from unittest.mock import patch

from app import clock
from app.models import Service
from app.seed import seed_services


def test_list_services_returns_seeded_catalog(client):
    response = client.get("/services")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 4
    for item in body:
        assert set(item) == {"id", "name", "description", "price", "duration_minutes"}
    corte = next(s for s in body if s["name"] == "Corte de cabelo")
    assert corte["duration_minutes"] == 60
    assert corte["price"] == 50.0


def test_seed_is_idempotent(db_session):
    seed_services(db_session)
    seed_services(db_session)

    assert db_session.query(Service).count() == 4


def test_now_local_is_sao_paulo():
    utc_instant = datetime(2026, 12, 10, 13, 0, tzinfo=timezone.utc)

    class FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return utc_instant.astimezone(tz)

    with patch.object(clock, "datetime", FakeDatetime):
        result = clock.now_local()

    assert result == datetime(2026, 12, 10, 10, 0)
    assert result.tzinfo is None
