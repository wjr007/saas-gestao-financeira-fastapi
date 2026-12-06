"""Erros de domínio (specs/03-modelo-dominio.md §3.6).

Levantados pelos casos de uso e traduzidos para HTTP na camada de
interface (src/interface/api/errors.py). Nenhum erro de domínio vaza
como 500.
"""


class DomainError(Exception):
    """Regra de negócio violada → HTTP 409."""


class NotFoundError(Exception):
    """Entidade inexistente → HTTP 404."""
