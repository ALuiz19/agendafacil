from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.seed import seed_services


def payload(service_id, start_at, **overrides):
    data = {
        "customer_name": "Maria Souza",
        "customer_contact": "(31) 99999-0000",
        "service_id": service_id,
        "start_at": start_at,
    }
    data.update(overrides)
    return data


def test_create_success_returns_201_active(client, service_id, tomorrow_at):
    response = client.post("/appointments", json=payload(service_id("Corte de cabelo"), tomorrow_at(10)))

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "ACTIVE"
    assert body["service_name"] == "Corte de cabelo"
    assert body["end_at"].endswith("T11:00:00")
    assert body["cancelled_at"] is None


@pytest.mark.parametrize("field", ["customer_name", "customer_contact"])
@pytest.mark.parametrize("value", [None, "", "   "], ids=["ausente", "vazio", "espacos"])
def test_missing_name_or_contact_returns_422(client, service_id, tomorrow_at, field, value):
    data = payload(service_id("Barba"), tomorrow_at(10))
    if value is None:
        del data[field]
    else:
        data[field] = value

    response = client.post("/appointments", json=data)

    assert response.status_code == 422
    assert client.get("/appointments").json() == []


def test_unknown_service_returns_422(client, tomorrow_at):
    response = client.post("/appointments", json=payload(999, tomorrow_at(10)))

    assert response.status_code == 422
    assert response.json()["error"] == "SERVICE_NOT_FOUND"


def test_past_date_returns_422(client, service_id, yesterday_at):
    response = client.post("/appointments", json=payload(service_id("Barba"), yesterday_at(10)))

    assert response.status_code == 422
    assert response.json()["error"] == "PAST_DATE"


@pytest.mark.parametrize(
    "service, hour, minute, expected",
    [
        ("Barba", 7, 30, 422),
        ("Corte de cabelo", 17, 30, 422),
        ("Barba", 17, 30, 201),
    ],
)
def test_outside_business_hours(client, service_id, tomorrow_at, service, hour, minute, expected):
    response = client.post("/appointments", json=payload(service_id(service), tomorrow_at(hour, minute)))

    assert response.status_code == expected
    if expected == 422:
        assert response.json()["error"] == "OUTSIDE_BUSINESS_HOURS"


def test_overlapping_considers_duration(client, service_id, tomorrow_at):
    assert client.post("/appointments", json=payload(service_id("Corte de cabelo"), tomorrow_at(10))).status_code == 201

    overlapping = client.post("/appointments", json=payload(service_id("Barba"), tomorrow_at(10, 30)))
    back_to_back = client.post("/appointments", json=payload(service_id("Barba"), tomorrow_at(11)))

    assert overlapping.status_code == 409
    assert overlapping.json() == {"error": "SLOT_UNAVAILABLE", "message": "Horário indisponível"}
    assert back_to_back.status_code == 201


def test_timezone_aware_inputs_conflict(client, service_id, tomorrow_at):
    day = tomorrow_at(0)[:10]
    first = client.post("/appointments", json=payload(service_id("Barba"), f"{day}T13:00:00Z"))
    second = client.post("/appointments", json=payload(service_id("Barba"), f"{day}T10:00:00-03:00"))

    assert first.status_code == 201
    assert first.json()["start_at"] == f"{day}T10:00:00"
    assert second.status_code == 409


def test_concurrent_same_slot_only_one_succeeds(tmp_path, tomorrow_at):
    engine = create_engine(f"sqlite:///{tmp_path / 'concorrencia.db'}",
                           connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as session:
        seed_services(session)

    def per_request_db():
        session = Session()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = per_request_db
    try:
        http = TestClient(app)
        body = payload(1, tomorrow_at(14))
        with ThreadPoolExecutor(max_workers=10) as pool:
            statuses = sorted(pool.map(lambda _: http.post("/appointments", json=body).status_code, range(10)))
    finally:
        app.dependency_overrides.clear()
        engine.dispose()

    assert statuses == [201] + [409] * 9
