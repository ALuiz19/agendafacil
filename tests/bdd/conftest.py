"""Definições de passos compartilhadas pelos cenários BDD (pytest-bdd)."""
from datetime import timedelta

import pytest
from pytest_bdd import given, parsers, then, when

from app.clock import now_local

DAY_OFFSETS = {"ontem": -1, "hoje": 0, "amanhã": 1}


def to_iso(dia: str, hora: str) -> str:
    """Converte 'amanhã' + '10:00' em ISO 8601 relativo à data atual."""
    day = (now_local() + timedelta(days=DAY_OFFSETS[dia])).date()
    return f"{day.isoformat()}T{hora}:00"


@pytest.fixture
def ctx():
    """Estado compartilhado entre os passos de um cenário."""
    return {}


def request_appointment(client, service_id, servico, dia, hora, nome="Cliente"):
    return client.post("/appointments", json={
        "customer_name": nome,
        "customer_contact": f"{nome.lower()}@email.com",
        "service_id": service_id(servico),
        "start_at": to_iso(dia, hora),
    })


# ---------- Dado ----------

@given(parsers.parse('que o serviço "{servico}" está cadastrado'))
def service_registered(client, servico):
    names = [s["name"] for s in client.get("/services").json()]
    assert servico in names


@given(parsers.parse('que o horário de {dia} às {hora} está disponível para "{servico}"'))
def slot_available(client, service_id, dia, hora, servico):
    day = to_iso(dia, hora)[:10]
    response = client.get("/appointments/availability",
                          params={"service_id": service_id(servico), "date": day})
    assert hora in response.json()["slots"]


@given(parsers.parse('que existe um agendamento ativo de "{servico}" para {dia} às {hora}'))
def active_appointment(client, service_id, ctx, servico, dia, hora):
    response = request_appointment(client, service_id, servico, dia, hora, "Ana")
    assert response.status_code == 201
    ctx["appointment"] = response.json()


@given("que esse agendamento já foi cancelado")
def already_cancelled(client, ctx):
    response = client.patch(f"/appointments/{ctx['appointment']['id']}/cancel")
    assert response.status_code == 200


# ---------- Quando ----------

@when(parsers.parse('o cliente "{nome}" solicita "{servico}" para {dia} às {hora}'))
def client_requests(client, service_id, ctx, nome, servico, dia, hora):
    ctx["response"] = request_appointment(client, service_id, servico, dia, hora, nome)


@when("o cliente solicita o cancelamento desse agendamento")
def client_cancels(client, ctx):
    ctx["response"] = client.patch(f"/appointments/{ctx['appointment']['id']}/cancel")


# ---------- Então ----------

@then(parsers.parse("o sistema deve responder com o status {status:d}"))
def response_status(ctx, status):
    assert ctx["response"].status_code == status, ctx["response"].text


@then(parsers.parse('o agendamento deve estar com o status "{status}"'))
def appointment_status(client, ctx, status):
    appointment_id = ctx["response"].json()["id"]
    assert client.get(f"/appointments/{appointment_id}").json()["status"] == status


@then(parsers.parse('deve informar o erro "{code}"'))
def error_code(ctx, code):
    assert ctx["response"].json()["error"] == code


@then("nenhum agendamento deve ter sido gravado")
def nothing_saved(client):
    assert client.get("/appointments").json() == []


@then(parsers.parse('o horário de {dia} às {hora} deve voltar a aceitar agendamentos de "{servico}"'))
def slot_released(client, service_id, dia, hora, servico):
    response = request_appointment(client, service_id, servico, dia, hora, "Bruno")
    assert response.status_code == 201
