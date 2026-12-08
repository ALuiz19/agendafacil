from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories import ServiceRepository
from app.schemas import ServiceOut

router = APIRouter(prefix="/services", tags=["Serviços"])


@router.get("", response_model=list[ServiceOut], summary="Consultar serviços (RF01)")
def list_services(db: Session = Depends(get_db)):
    return ServiceRepository(db).list_all()
