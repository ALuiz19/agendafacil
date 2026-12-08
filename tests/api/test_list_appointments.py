def create(client, service_id, start_at, name="Cliente"):
    response = client.post("/appointments", json={
        "customer_name": name,
        "customer_contact": "cliente@email.com",
        "service_id": service_id,
        "start_at": start_at,
    })
    assert response.status_code == 201
    return response.json()


def test_list_and_get(client, service_id, tomorrow_at):
    first = create(client, service_id("Barba"), tomorrow_at(9), "Ana")
    create(client, service_id("Barba"), tomorrow_at(10), "Bruno")

    assert len(client.get("/appointments").json()) == 2
    assert client.get("/appointments", params={"status": "CANCELLED"}).json() == []
    assert client.get("/appointments", params={"date": tomorrow_at(0)[:10]}).json()[0]["customer_name"] == "Ana"

    found = client.get(f"/appointments/{first['id']}")
    assert found.status_code == 200
    assert found.json() == first

    missing = client.get("/appointments/999")
    assert missing.status_code == 404
    assert missing.json()["error"] == "APPOINTMENT_NOT_FOUND"
