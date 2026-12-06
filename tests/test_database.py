"""Testes da base de dados (RNF-09, RNF-10)."""

import os
import subprocess
import sys

from sqlalchemy import create_engine, inspect

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_alembic_migration_creates_tables(tmp_path):
    """alembic upgrade head cria as 4 tabelas em um banco vazio."""
    db_file = tmp_path / "alembic.db"
    env = dict(os.environ, DATABASE_URL=f"sqlite:///{db_file}")
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    engine = create_engine(f"sqlite:///{db_file}")
    tables = set(inspect(engine).get_table_names())
    assert {"products", "orders", "order_items", "payments"} <= tables
    assert "alembic_version" in tables
