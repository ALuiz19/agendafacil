from datetime import timedelta

from app.clock import now_local
from app.models import Appointment
from app.seed import seed_appointments


def test_seed_appointments_is_deterministic_and_conflict_free(db_session):
    start = (now_local() + timedelta(days=7)).date()

    created = seed_appointments(db_session, 200, start)

    rows = db_session.query(Appointment).order_by(Appointment.start_at).all()
    assert created == len(rows) > 0
    assert all(a.start_at.date() >= start for a in rows)
    for previous, current in zip(rows, rows[1:]):
        assert previous.end_at <= current.start_at  # RN04: sem sobreposição
    assert any(a.start_at.date() == start for a in rows)  # o dia do teste de carga tem dados


def test_seed_appointments_same_seed_same_result(db_session):
    start = (now_local() + timedelta(days=7)).date()
    first = seed_appointments(db_session, 50, start)
    starts_first = [a.start_at for a in db_session.query(Appointment).order_by(Appointment.id)]

    db_session.query(Appointment).delete()
    db_session.commit()
    second = seed_appointments(db_session, 50, start)
    starts_second = [a.start_at for a in db_session.query(Appointment).order_by(Appointment.id)]

    assert first == second
    assert starts_first == starts_second


def test_seed_cli_fails_when_no_appointment_is_created(capsys):
    import pytest

    from app.seed import main

    with pytest.raises(SystemExit) as exc:
        main(["--reset", "--appointments", "10", "--start-date", "2020-01-06"])

    assert exc.value.code != 0
    assert "nenhum agendamento" in capsys.readouterr().err.lower()
