from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.database import IS_MEMORY, Base, SessionLocal, engine
from app.errors import DomainError, PersistenceUnavailable
from app.routers import appointments, services
from app.seed import seed_services


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not IS_MEMORY:
        Base.metadata.create_all(engine)
        with SessionLocal() as session:
            seed_services(session)
    yield


def _error(exc: type[DomainError] | DomainError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code,
                        content={"error": exc.code, "message": exc.message})


def create_app() -> FastAPI:
    application = FastAPI(
        title="AgendaFácil",
        description="API de agendamento de serviços — Trabalho Final de Teste de Software",
        version="1.0.0",
        lifespan=lifespan,
    )
    application.include_router(services.router)
    application.include_router(appointments.router)

    @application.exception_handler(DomainError)
    def handle_domain_error(_: Request, exc: DomainError):
        return _error(exc)

    @application.exception_handler(SQLAlchemyError)
    def handle_db_error(_: Request, __: SQLAlchemyError):
        return _error(PersistenceUnavailable)

    return application


app = create_app()
