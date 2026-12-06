"""Engine, sessão e healthcheck do banco (RNF-09, RF-13).

- O engine é criado uma vez a partir de `settings.database_url`.
- `get_db` é a dependência do FastAPI: uma sessão por request, fechada
  ao fim do request.
- `init_db` cria as tabelas (desenvolvimento); em produção use Alembic.
- `check_connection` executa `SELECT 1` para o healthcheck `GET /db`.
"""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from src.config import settings
from src.infrastructure.database.base import Base

connect_args = {"check_same_thread": False} if settings.is_sqlite else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db() -> None:
    """Cria as tabelas se não existirem (desenvolvimento/teste)."""
    # Importa os models para registrá-los no metadata antes do create_all.
    import src.infrastructure.database.models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db() -> Iterator[Session]:
    """Uma sessão por request (dependência do FastAPI)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_connection() -> bool:
    """True se o banco responde a SELECT 1."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False
