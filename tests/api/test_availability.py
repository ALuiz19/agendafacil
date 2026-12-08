def availability(client, service_id, day):
    return client.get("/appointments/availability", params={"service_id": service_id, "date": day})


def test_availability_empty_day(client, service_id, tomorrow_at):
    day = tomorrow_at(0)[:10]

    response = availability(client, service_id("Corte de cabelo"), day)

    assert response.status_code == 200
    body = response.json()
    assert body["date"] == day
    assert body["service_id"] == service_id("Corte de cabelo")
    assert len(body["slots"]) == 19
    assert body["slots"][0] == "08:00"
    assert body["slots"][-1] == "17:00"


def test_availability_excludes_conflicts(client, service_id, tomorrow_at):
    client.post("/appointments", json={
        "customer_name": "Carla", "customer_contact": "carla@email.com",
        "service_id": service_id("Corte de cabelo"), "start_at": tomorrow_at(10),
    })

    slots = availability(client, service_id("Barba"), tomorrow_at(0)[:10]).json()["slots"]

    assert "10:00" not in slots
    assert "10:30" not in slots
    assert "09:30" in slots
    assert "11:00" in slots


def test_availability_excludes_past_slots(client, service_id, yesterday_at):
    assert availability(client, service_id("Barba"), yesterday_at(0)[:10]).json()["slots"] == []


def test_availability_unknown_service(client, tomorrow_at):
    response = availability(client, 999, tomorrow_at(0)[:10])

    assert response.status_code == 422
    assert response.json()["error"] == "SERVICE_NOT_FOUND"


def test_routes_not_shadowed(client, service_id, tomorrow_at):
    assert availability(client, service_id("Barba"), tomorrow_at(0)[:10]).status_code == 200
    assert client.get("/appointments/abc").status_code == 422
