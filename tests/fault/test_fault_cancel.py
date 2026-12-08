"""F2 — RF04: falha ao atualizar o status no cancelamento, antes do commit."""
from unittest.mock import patch

from app.repositories import AppointmentRepository
from tests.fault.conftest import DB_UNAVAILABLE, fail_after


def test_cancel_failure_keeps_appointment_active(client, new_appointment):
    appt = client.post("/appointments", json=new_appointment()).json()

    with patch.object(AppointmentRepository, "save_status",
                      fail_after(AppointmentRepository.save_status)):
        response = client.patch(f"/appointments/{appt['id']}/cancel")

    assert response.status_code == 503
    assert response.json() == DB_UNAVAILABLE
    stored = client.get(f"/appointments/{appt['id']}").json()
    assert stored["status"] == "ACTIVE"
    assert stored["cancelled_at"] is None


def test_cancel_failure_keeps_slot_occupied(client, new_appointment):
    appt = client.post("/appointments", json=new_appointment()).json()

    with patch.object(AppointmentRepository, "save_status",
                      fail_after(AppointmentRepository.save_status)):
        client.patch(f"/appointments/{appt['id']}/cancel")

    # RN04 preservada: como o cancelamento não se concretizou, o horário segue ocupado
    assert client.post("/appointments", json=new_appointment()).status_code == 409
    # Falha resolvida: o cancelamento pode ser repetido com sucesso
    assert client.patch(f"/appointments/{appt['id']}/cancel").status_code == 200
