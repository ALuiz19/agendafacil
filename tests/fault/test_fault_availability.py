"""F3 — RF05: banco indisponível durante a consulta de horários (leitura)."""
from unittest.mock import patch

from app.repositories import AppointmentRepository
from tests.fault.conftest import DB_UNAVAILABLE, simulated_db_error


def test_read_failure_returns_503_not_empty_slots(client, service_id, tomorrow_at, new_appointment):
    client.post("/appointments", json=new_appointment())
    params = {"service_id": service_id("Corte de cabelo"), "date": tomorrow_at(0)[:10]}

    with patch.object(AppointmentRepository, "list_active_on_day", side_effect=simulated_db_error()):
        response = client.get("/appointments/availability", params=params)

    # Não pode devolver 500 genérico nem uma lista vazia/completa ("tudo livre")
    assert response.status_code == 503
    assert response.json() == DB_UNAVAILABLE

    # Falha resolvida: a consulta volta a funcionar e os dados não mudaram
    recovered = client.get("/appointments/availability", params=params)
    assert recovered.status_code == 200
    assert "10:00" not in recovered.json()["slots"]
    assert len(client.get("/appointments").json()) == 1
