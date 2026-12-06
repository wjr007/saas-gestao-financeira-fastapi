"""Base declarativa do SQLAlchemy (RNF-09, RNF-10).

Todos os models herdam de Base; o Alembic usa Base.metadata como
target_metadata (ver alembic/env.py).
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
