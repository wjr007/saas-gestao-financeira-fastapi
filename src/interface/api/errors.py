"""Handlers de erro padronizados (RNF-05).

Corpo único para todos os erros: {"detail": ..., "code": ...}.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.domain.errors import DomainError, NotFoundError

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error_handler(
        _request: Request, exc: DomainError
    ) -> JSONResponse:
        logger.warning("Regra de negócio violada: %s", exc)
        return JSONResponse(
            status_code=409,
            content={"detail": str(exc), "code": "BUSINESS_RULE"},
        )

    @app.exception_handler(NotFoundError)
    async def not_found_handler(
        _request: Request, exc: NotFoundError
    ) -> JSONResponse:
        logger.warning("Entidade não encontrada: %s", exc)
        return JSONResponse(
            status_code=404,
            content={"detail": str(exc), "code": "NOT_FOUND"},
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Erro inesperado: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Erro interno do servidor", "code": "INTERNAL_ERROR"},
        )
