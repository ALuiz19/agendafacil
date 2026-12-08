from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.clock import LOCAL_TZ

# Ids cabem num inteiro de 64 bits (limite do SQLite); valores maiores viram 422, não 500.
MAX_ID = 2**63 - 1


class ServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    price: float
    duration_minutes: int


class AppointmentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: str = Field(min_length=1, max_length=120, examples=["Maria Souza"])
    customer_contact: str = Field(min_length=1, max_length=120, examples=["(31) 99999-0000"])
    service_id: int = Field(le=MAX_ID, examples=[1])
    start_at: datetime = Field(examples=["2026-12-15T10:00:00"])

    @field_validator("start_at")
    @classmethod
    def to_local_naive(cls, value: datetime) -> datetime:
        if value.tzinfo is not None:
            value = value.astimezone(LOCAL_TZ).replace(tzinfo=None)
        return value


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    customer_contact: str
    service_id: int
    service_name: str
    start_at: datetime
    end_at: datetime
    status: str
    created_at: datetime
    cancelled_at: datetime | None


class AvailabilityOut(BaseModel):
    date: date
    service_id: int
    slots: list[str]
