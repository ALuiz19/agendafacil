import pytest


@pytest.fixture
def book(client, service_id, tomorrow_at):
    def _book(service="Corte de cabelo", hour=10):
        response = client.post("/appointments", json={
            "customer_name": "João Lima",
            "customer_contact": "joao@email.com",
            "service_id": service_id(service),
            "start_at": tomorrow_at(hour),
        })
        return response
    return _book


def test_cancel_active_returns_cancelled(client, book):
    appt = book().json()

    response = client.patch(f"/appointments/{appt['id']}/cancel")

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    assert response.json()["cancelled_at"] is not None
    assert client.get(f"/appointments/{appt['id']}").json()["status"] == "CANCELLED"


def test_cancel_unknown_returns_404(client):
    response = client.patch("/appointments/999/cancel")

    assert response.status_code == 404
    assert response.json()["error"] == "APPOINTMENT_NOT_FOUND"


def test_cancel_twice_returns_409(client, book):
    appt = book().json()
    first = client.patch(f"/appointments/{appt['id']}/cancel")

    second = client.patch(f"/appointments/{appt['id']}/cancel")

    assert second.status_code == 409
    assert second.json()["error"] == "ALREADY_CANCELLED"
    assert client.get(f"/appointments/{appt['id']}").json()["cancelled_at"] == first.json()["cancelled_at"]


def test_cancel_frees_slot(client, book):
    appt = book().json()
    assert book().status_code == 409

    client.patch(f"/appointments/{appt['id']}/cancel")

    assert book().status_code == 201
