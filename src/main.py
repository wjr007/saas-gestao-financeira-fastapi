"""Entrypoint da API (RNF-11).

Cria o app FastAPI com: CORS configurável, logs por request, handlers
de erro padronizados e as rotas. Rode com:

    uvicorn src.main:app --reload
"""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request

from src.config import settings
from src.infrastructure.database.session import init_db
from src.interface.api.errors import register_exception_handlers
from src.interface.api.routers import router

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Cria as tabelas em desenvolvimento (em produção, use Alembic)."""
    init_db()
    logger.info(
        "API iniciada (env=%s, database=%s)",
        settings.env,
        settings.database_dialect,
    )
    yield


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        description=(
            "API de demonstração — SaaS de gestão financeira "
            "(catálogo, pedidos e pagamentos). "
            "FastAPI + Clean Architecture + SDD. Ver specs/ e docs/."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):  # type: ignore[no-untyped-def]
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "%s %s -> %s (%.1f ms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    register_exception_handlers(app)
    app.include_router(router)
    return app


app = create_app()
