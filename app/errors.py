"""Erros de domínio: cada um sabe seu status HTTP, código e mensagem."""


class DomainError(Exception):
    status_code: int = 400
    code: str = "DOMAIN_ERROR"
    message: str = "Erro de regra de negócio"


class ServiceNotFound(DomainError):
    status_code, code, message = 422, "SERVICE_NOT_FOUND", "Serviço não encontrado"


class PastDate(DomainError):
    status_code, code = 422, "PAST_DATE"
    message = "Não é possível agendar para data/horário passado"


class OutsideBusinessHours(DomainError):
    status_code, code = 422, "OUTSIDE_BUSINESS_HOURS"
    message = "Horário fora do funcionamento (08:00–18:00)"


class SlotUnavailable(DomainError):
    status_code, code, message = 409, "SLOT_UNAVAILABLE", "Horário indisponível"


class AppointmentNotFound(DomainError):
    status_code, code, message = 404, "APPOINTMENT_NOT_FOUND", "Agendamento não encontrado"


class AlreadyCancelled(DomainError):
    status_code, code, message = 409, "ALREADY_CANCELLED", "Agendamento já está cancelado"


class PersistenceUnavailable(DomainError):
    status_code, code = 503, "DATABASE_UNAVAILABLE"
    message = "Falha temporária ao acessar os dados. Tente novamente"
