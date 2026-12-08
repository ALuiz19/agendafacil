from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import MAX_ID, AppointmentCreate, AppointmentOut, AvailabilityOut
from app.services import AppointmentService

router = APIRouter(prefix="/appointments", tags=["Agendamentos"])

ERRORS = {
    404: {"description": "Agendamento não encontrado"},
    409: {"description": "Conflito com regra de negócio"},
    422: {"description": "Dados inválidos ou regra de negócio violada"},
    503: {"description": "Falha temporária no banco de dados"},
}


AppointmentId = Annotated[int, Path(le=MAX_ID)]


def get_service(db: Session = Depends(get_db)) -> AppointmentService:
    return AppointmentService(db)


@router.post("", response_model=AppointmentOut, status_code=201,
             summary="Realizar agendamento (RF02)", responses=ERRORS)
def create_appointment(data: AppointmentCreate, service: AppointmentService = Depends(get_service)):
    return service.create(data)


@router.get("", response_model=list[AppointmentOut], summary="Consultar agendamentos (RF03)")
def list_appointments(
    status: Literal["ACTIVE", "CANCELLED"] | None = None,
    day: date | None = Query(None, alias="date"),
    service: AppointmentService = Depends(get_service),
):
    return service.list(status, day)


# Declarada antes de "/{appointment_id}" para não ser capturada por ela.
@router.get("/availability", response_model=AvailabilityOut,
            summary="Consultar horários disponíveis (RF05)", responses=ERRORS)
def get_availability(
    service_id: Annotated[int, Query(le=MAX_ID)],
    day: date = Query(alias="date"),
    service: AppointmentService = Depends(get_service),
):
    return AvailabilityOut(date=day, service_id=service_id,
                           slots=service.availability(service_id, day))


@router.get("/{appointment_id}", response_model=AppointmentOut,
            summary="Consultar um agendamento (RF03)", responses=ERRORS)
def get_appointment(appointment_id: AppointmentId, service: AppointmentService = Depends(get_service)):
    return service.get(appointment_id)


@router.patch("/{appointment_id}/cancel", response_model=AppointmentOut,
              summary="Cancelar agendamento (RF04)", responses=ERRORS)
def cancel_appointment(appointment_id: AppointmentId, service: AppointmentService = Depends(get_service)):
    return service.cancel(appointment_id)
