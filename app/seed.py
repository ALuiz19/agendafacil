"""Carga de dados iniciais.

Uso:
    python -m app.seed [--reset] [--appointments N --start-date AAAA-MM-DD]
"""
import argparse
import random
import sys
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.errors import DomainError
from app.models import Service

SERVICES = [
    ("Corte de cabelo", "Corte masculino ou feminino, com lavagem", 50.00, 60),
    ("Barba", "Aparar e modelar a barba com toalha quente", 30.00, 30),
    ("Manicure", "Cutilagem e esmaltação das unhas das mãos", 40.00, 45),
    ("Massagem", "Massagem relaxante de corpo inteiro", 120.00, 90),
]


def seed_services(session: Session) -> None:
    existing = set(session.scalars(select(Service.name)))
    for name, description, price, duration in SERVICES:
        if name not in existing:
            session.add(Service(name=name, description=description,
                                price=price, duration_minutes=duration))
    session.commit()


CUSTOMERS = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabi", "Hugo"]
RANDOM_SEED = 42
BUSINESS_DAYS = 10


def _business_days(start: date, count: int) -> list[date]:
    days, current = [], start
    while len(days) < count:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


def seed_appointments(session: Session, count: int, start: date) -> int:
    """Tenta criar `count` agendamentos aleatórios (semente fixa) nos próximos dias
    úteis a partir de `start`. Cada um passa pelas regras de negócio; os que
    conflitam são descartados. Retorna quantos foram criados."""
    from app.schemas import AppointmentCreate
    from app.services import AppointmentService

    rng = random.Random(RANDOM_SEED)
    service_ids = list(session.scalars(select(Service.id).order_by(Service.id)))
    days = _business_days(start, BUSINESS_DAYS)
    appointments = AppointmentService(session)
    created = 0
    for i in range(count):
        day = days[i % len(days)]
        hour, minute = rng.randint(8, 17), rng.choice([0, 30])
        name = rng.choice(CUSTOMERS)
        try:
            appointments.create(AppointmentCreate(
                customer_name=name,
                customer_contact=f"{name.lower()}@email.com",
                service_id=rng.choice(service_ids),
                start_at=datetime(day.year, day.month, day.day, hour, minute),
            ))
            created += 1
        except DomainError:
            pass
    return created


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Carga de dados do AgendaFácil")
    parser.add_argument("--reset", action="store_true", help="apaga e recria as tabelas")
    parser.add_argument("--appointments", type=int, default=0, metavar="N",
                        help="cria até N agendamentos para teste de carga")
    parser.add_argument("--start-date", type=date.fromisoformat, metavar="AAAA-MM-DD",
                        help="primeiro dia dos agendamentos gerados")
    args = parser.parse_args(argv)
    if args.appointments and not args.start_date:
        parser.error("--appointments exige --start-date")

    if args.reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        seed_services(session)
        print("Serviços carregados.")
        if args.appointments:
            created = seed_appointments(session, args.appointments, args.start_date)
            print(f"Agendamentos criados: {created} de {args.appointments} tentativas "
                  f"(os conflitantes foram descartados).")
            if created == 0:
                print("ERRO: nenhum agendamento foi criado. Use uma --start-date futura "
                      "(dias passados são rejeitados pela regra RN03).", file=sys.stderr)
                sys.exit(1)


if __name__ == "__main__":
    main()
