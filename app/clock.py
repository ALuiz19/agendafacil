"""Fonte única do "agora" da aplicação, sempre no horário de Brasília."""
from datetime import datetime
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("America/Sao_Paulo")


def now_local() -> datetime:
    """Data/hora atual em America/Sao_Paulo, sem fuso (naive)."""
    return datetime.now(LOCAL_TZ).replace(tzinfo=None)
