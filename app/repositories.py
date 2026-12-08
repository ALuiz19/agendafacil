from __future__ import annotations

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ACTIVE, Appointment, Service


class ServiceRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_all(self) -> list[Service]:
        return list(self.session.scalars(select(Service).order_by(Service.id)))

    def get(self, service_id: int) -> Service | None:
        return self.session.get(Service, service_id)


class AppointmentRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, appt: Appointment) -> Appointment:
        self.session.add(appt)
        self.session.flush()
        return appt

    def get(self, appointment_id: int) -> Appointment | None:
        return self.session.get(Appointment, appointment_id)

    def list(self, status: str | None = None, day: date | None = None) -> list[Appointment]:
        query = select(Appointment).order_by(Appointment.start_at, Appointment.id)
        if status:
            query = query.where(Appointment.status == status)
        if day:
            start = datetime.combine(day, time.min)
            query = query.where(Appointment.start_at >= start,
                                Appointment.start_at < start + timedelta(days=1))
        return list(self.session.scalars(query))

    def find_conflicts(self, start: datetime, end: datetime) -> list[Appointment]:
        query = select(Appointment).where(
            Appointment.status == ACTIVE,
            Appointment.start_at < end,
            Appointment.end_at > start,
        )
        return list(self.session.scalars(query))

    def list_active_on_day(self, day: date) -> list[Appointment]:
        return self.list(status=ACTIVE, day=day)

    def save_status(self, appt: Appointment, status: str, cancelled_at: datetime | None) -> None:
        appt.status = status
        appt.cancelled_at = cancelled_at
        self.session.flush()
