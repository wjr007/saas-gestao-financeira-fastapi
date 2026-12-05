# Backend

## Como rodar

Pré-requisitos: Python 3.12+.

```bash
# 1. Criar e ativar o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Rodar a API (SQLite por padrão, sem configurar nada)
uvicorn src.main:app --reload

# 4. Abrir a documentação interativa
# http://localhost:8000/docs
```

Variáveis de ambiente (ver `src/config.py` e `docs/banco-de-dados.md`):

| Variável | Padrão | Descrição |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./app.db` | URL de conexão do banco |
| `ENV` | `development` | `development` / `test` / `production` |
| `LOG_LEVEL` | `INFO` | Nível de log (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `CORS_ORIGINS` | `*` | Origens permitidas, separadas por vírgula |

## Estrutura de pastas

```text
.
├── specs/                      # Especificação (fonte da verdade, SDD)
├── docs/                       # Documentação (arquitetura, banco, backend, regras, pipeline, tarefas)
├── src/
│   ├── main.py                 # Entrypoint: cria o app FastAPI (CORS, logs, erros, rotas)
│   ├── config.py               # Settings por ambiente (variáveis de ambiente)
│   ├── domain/                 # Entidades, enums, erros, interfaces de repositório
│   │   ├── entities.py
│   │   ├── errors.py
│   │   └── repositories.py
│   ├── application/            # Casos de uso e DTOs de entrada
│   │   ├── dtos.py
│   │   └── use_cases.py
│   ├── infrastructure/         # Detalhes externos
│   │   ├── database/           # base.py, models.py, session.py
│   │   └── repositories_sqlalchemy.py
│   └── interface/              # Camada HTTP
│       └── api/
│           ├── schemas.py      # Schemas Pydantic (request/response)
│           ├── dependencies.py # get_db, montagem de repositórios/casos de uso
│           ├── errors.py       # Handlers DomainError/NotFoundError → HTTP
│           └── routers.py      # Endpoints (products, orders, payments, health)
├── tests/                      # pytest (domínio, casos de uso, API, arquitetura, banco)
├── alembic/                    # Migrations
├── .github/workflows/ci.yml    # Pipeline de CI
├── requirements.txt
└── README.md
```

## Endpoints

Contratos completos em `specs/04-api.md`. Resumo:

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/health` | Saúde da API (RF-12) |
| `GET` | `/db` | Saúde do banco (RF-13) |
| `POST` | `/products` | Criar produto (RF-01) |
| `GET` | `/products` | Listar produtos (RF-02) |
| `GET` | `/products/{id}` | Consultar produto (RF-03) |
| `POST` | `/orders` | Criar pedido (RF-04/05/06) |
| `GET` | `/orders` | Listar pedidos |
| `GET` | `/orders/{id}` | Consultar pedido |
| `POST` | `/orders/{id}/cancel` | Cancelar pedido (RF-07) |
| `POST` | `/orders/{id}/payments` | Criar pagamento (RF-08/09) |
| `GET` | `/orders/{id}/payments` | Listar pagamentos do pedido |
| `POST` | `/payments/{id}/approve` | Aprovar pagamento (RF-10) |
| `POST` | `/payments/{id}/decline` | Recusar pagamento (RF-11) |
| `POST` | `/payments/{id}/refund` | Estornar pagamento (RF-11) |

Documentação interativa (OpenAPI/Swagger): `http://localhost:8000/docs`.

## Tratamento de erros (RNF-05)

Todo erro segue o mesmo corpo: `{"detail": "...", "code": "..."}`.

| HTTP | `code` | Quando |
|---|---|---|
| 404 | `NOT_FOUND` | Entidade inexistente |
| 409 | `BUSINESS_RULE` | Regra de negócio violada |
| 422 | — | Validação de entrada (FastAPI/Pydantic) |
| 500 | `INTERNAL_ERROR` | Erro inesperado |
| 503 | `DB_UNAVAILABLE` | Banco indisponível (`GET /db`) |

## Logs e CORS (RNF-11)

- **Logs:** configurados em `src/main.py` (`logging` padrão do Python,
  nível por `LOG_LEVEL`). Cada request gera uma linha com método, rota,
  status e duração. Erros de domínio são logados como `WARNING`; erros
  inesperados, como `ERROR` com stack trace.
- **CORS:** middleware do FastAPI, origens por `CORS_ORIGINS` (padrão
  `*` em desenvolvimento). Em produção, configure a lista de origens do
  frontend.

## Testes

```bash
pytest            # todos os testes
pytest -v         # verboso
pytest tests/test_use_cases.py   # só casos de uso
```

Ver o plano completo em `specs/05-testes.md`.
