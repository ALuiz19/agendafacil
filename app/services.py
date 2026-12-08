from __future__ import annotations

"""Regras de negócio do AgendaFácil (RN01–RN07)."""
import threading
from datetime import date, datetime, time, timedelta

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.clock import now_local
from app.errors import (
    AlreadyCancelled,
    AppointmentNotFound,
    OutsideBusinessHours,
    PastDate,
    PersistenceUnavailable,
    ServiceNotFound,
    SlotUnavailable,
)
from app.models import ACTIVE, CANCELLED, Appointment, Service
from app.repositories import AppointmentRepository, ServiceRepository
from app.schemas import AppointmentCreate

OPENING = time(8, 0)
CLOSING = time(18, 0)
SLOT_STEP = timedelta(minutes=30)

# Serializa "verificar conflito + gravar" dentro do processo (RN04 sob concorrência).
# Só protege com 1 worker do Uvicorn; com vários processos seria preciso uma trava no banco.
_booking_lock = threading.Lock()


class AppointmentService:
    def __init__(self, session: Session):
        self.session = session
        self.services = ServiceRepository(session)
        self.appointments = AppointmentRepository(session)

    def create(self, data: AppointmentCreate) -> Appointment:
        service = self._get_service(data.service_id)                     # RN02
        start = data.start_at
        end = start + timedelta(minutes=service.duration_minutes)
        if start <= now_local():                                          # RN03
            raise PastDate
        if not self._within_business_hours(start, end):
            raise OutsideBusinessHours

        with _booking_lock:
            try:
                if self.appointments.find_conflicts(start, end):          # RN04
                    raise SlotUnavailable
                appt = self.appointments.add(Appointment(
                    customer_name=data.customer_name,
                    customer_contact=data.customer_contact,
                    service_id=service.id,
                    start_at=start,
                    end_at=end,
                    status=ACTIVE,
                    created_at=now_local(),
                ))
                self.session.commit()                                     # RN07
            except SQLAlchemyError as exc:
                self.session.rollback()
                raise PersistenceUnavailable from exc
        return appt

    def get(self, appointment_id: int) -> Appointment:
        appt = self.appointments.get(appointment_id)
        if appt is None:
            raise AppointmentNotFound
        return appt

    def cancel(self, appointment_id: int) -> Appointment:
        appt = self.get(appointment_id)                                   # RN05
        if appt.status == CANCELLED:
            raise AlreadyCancelled
        try:
            self.appointments.save_status(appt, CANCELLED, now_local())   # RN06
            self.session.commit()
        except SQLAlchemyError as exc:
            self.session.rollback()
            raise PersistenceUnavailable from exc
        return appt

    def availability(self, service_id: int, day: date) -> list[str]:
        service = self._get_service(service_id)
        duration = timedelta(minutes=service.duration_minutes)
        busy = [(a.start_at, a.end_at) for a in self.appointments.list_active_on_day(day)]
        now = now_local()
        closing = datetime.combine(day, CLOSING)

        slots = []
        start = datetime.combine(day, OPENING)
        while start + duration <= closing:
            end = start + duration
            free = all(not (b_start < end and start < b_end) for b_start, b_end in busy)
            if start > now and free:
                slots.append(start.strftime("%H:%M"))
            start += SLOT_STEP
        return slots

    def list(self, status: str | None = None, day: date | None = None) -> list[Appointment]:
        return self.appointments.list(status, day)

    def _get_service(self, service_id: int) -> Service:
        service = self.services.get(service_id)
        if service is None:
            raise ServiceNotFound
        return service

    @staticmethod
    def _within_business_hours(start: datetime, end: datetime) -> bool:
        opening = datetime.combine(start.date(), OPENING)
        closing = datetime.combine(start.date(), CLOSING)
        return opening <= start and end <= closing
