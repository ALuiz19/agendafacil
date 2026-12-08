"""Ids fora do intervalo de um inteiro de 64 bits não podem derrubar a API (500)."""
HUGE = 99999999999999999999


def test_huge_appointment_id_returns_422(client):
    assert client.get(f"/appointments/{HUGE}").status_code == 422
    assert client.patch(f"/appointments/{HUGE}/cancel").status_code == 422


def test_huge_service_id_returns_422(client, tomorrow_at):
    created = client.post("/appointments", json={
        "customer_name": "Ana", "customer_contact": "ana@email.com",
        "service_id": HUGE, "start_at": tomorrow_at(10),
    })
    availability = client.get("/appointments/availability",
                              params={"service_id": HUGE, "date": tomorrow_at(0)[:10]})

    assert created.status_code == 422
    assert availability.status_code == 422
