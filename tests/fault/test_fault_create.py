"""F1 — RF02: falha na persistência do agendamento, depois do INSERT e antes do commit."""
from unittest.mock import patch

from app.repositories import AppointmentRepository
from tests.fault.conftest import DB_UNAVAILABLE, fail_after


def test_persist_failure_returns_503_and_saves_nothing(client, new_appointment):
    with patch.object(AppointmentRepository, "add", fail_after(AppointmentRepository.add)):
        response = client.post("/appointments", json=new_appointment())

    # Resposta adequada: erro controlado, sem stack trace
    assert response.status_code == 503
    assert response.json() == DB_UNAVAILABLE
    # Consistência: o INSERT parcial foi desfeito
    assert client.get("/appointments").json() == []


def test_slot_is_not_left_locked_after_persist_failure(client, new_appointment):
    with patch.object(AppointmentRepository, "add", fail_after(AppointmentRepository.add)):
        client.post("/appointments", json=new_appointment())

    # Falha resolvida: o mesmo pedido deve ser aceito (o horário não ficou "preso")
    retry = client.post("/appointments", json=new_appointment())

    assert retry.status_code == 201
    assert len(client.get("/appointments").json()) == 1
