"""Configuração por ambiente (RNF-11).

Toda a configuração vem de variáveis de ambiente, com padrões seguros
para desenvolvimento. Nenhum segredo é lido de arquivo versionado.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _split_origins(raw: str) -> list[str]:
    return [o.strip() for o in raw.split(",") if o.strip()]


@dataclass
class Settings:
    """Settings da aplicação, lidas do ambiente."""

    app_name: str = "SaaS Gestão Financeira"
    app_version: str = "0.1.0"
    env: str = field(default_factory=lambda: os.getenv("ENV", "development"))
    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").upper()
    )
    # SQLite por padrão (RNF-03). Produção: postgresql+psycopg2://... (RNF-09).
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./app.db")
    )
    cors_origins: list[str] = field(
        default_factory=lambda: _split_origins(os.getenv("CORS_ORIGINS", "*"))
    )

    @property
    def database_dialect(self) -> str:
        """Dialeto do banco (ex.: 'sqlite', 'postgresql') — sem credenciais."""
        return self.database_url.split(":", 1)[0].split("+", 1)[0]

    @property
    def is_sqlite(self) -> bool:
        return self.database_dialect == "sqlite"


settings = Settings()
