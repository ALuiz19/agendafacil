"""Utilitários de injeção de falhas."""
import pytest
from sqlalchemy.exc import OperationalError

DB_UNAVAILABLE = {
    "error": "DATABASE_UNAVAILABLE",
    "message": "Falha temporária ao acessar os dados. Tente novamente",
}


def simulated_db_error() -> OperationalError:
    """Erro que o SQLAlchemy lança quando o banco falha (ex.: disco, lock, conexão)."""
    return OperationalError("simulated", {}, Exception("disk I/O error"))


def fail_after(original):
    """Executa o método original (o SQL é enviado ao banco) e só então falha,
    simulando uma queda entre a escrita e o commit da transação."""
    def wrapper(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise simulated_db_error()
    return wrapper


@pytest.fixture
def new_appointment(service_id, tomorrow_at):
    return lambda hour=10: {
        "customer_name": "Maria Souza",
        "customer_contact": "maria@email.com",
        "service_id": service_id("Corte de cabelo"),
        "start_at": tomorrow_at(hour),
    }
