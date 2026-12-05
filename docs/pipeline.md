# Pipeline (CI/CD)

## CI — o que roda hoje (GitHub Actions)

Workflow: `.github/workflows/ci.yml`. Dispara em todo `push` e `pull_request`
para a branch `main`.

| Etapa | O que faz | Comando |
|---|---|---|
| Checkout | Baixa o código | `actions/checkout@v4` |
| Setup Python | Instala Python 3.12 | `actions/setup-python@v5` |
| Instalar dependências | Instala runtime + dev | `pip install -r requirements.txt -r requirements-dev.txt` |
| Lint | Verifica estilo e erros estáticos | `ruff check src tests` |
| Testes | Roda toda a suíte | `pytest` |

Se qualquer etapa falhar, o push/PR fica vermelho e o merge deve ser
bloqueado (recomendado: ativar *branch protection* na `main` exigindo
o check do CI).

```text
push / PR → checkout → Python 3.12 → pip install → ruff check → pytest
                                                              ├─ OK → verde
                                                              └─ falha → vermelho
```

## CD — deploy (planejado, não implementado)

O deploy ainda **não** está automatizado — fora de escopo desta versão.
O caminho previsto, quando houver um ambiente de produção:

| Etapa | O que faria |
|---|---|
| Build | Construir imagem Docker (`python:3.12-slim` + `requirements.txt`) |
| Migrations | `alembic upgrade head` contra o `DATABASE_URL` de produção, **antes** de subir a nova versão |
| Deploy | Subir a imagem (ex.: VPS, Fly.io, Render ou AWS) com `DATABASE_URL`, `ENV=production` e `CORS_ORIGINS` do frontend |
| Smoke test | `GET /health` e `GET /db` devem responder `200` após o deploy |
| Rollback | Voltar para a imagem anterior; `alembic downgrade -1` só se a migration for reversível e segura |

## Como rodar o pipeline localmente (antes de dar push)

```bash
ruff check src tests   # lint
pytest                 # testes
```

## Regras do pipeline

1. A `main` deve estar sempre verde: nada é mergeado com CI vermelho.
2. Todo requisito novo entra com teste (ver `specs/05-testes.md`).
3. Mudança de schema do banco entra com migration Alembic no mesmo PR.
4. Spec e docs são atualizados no mesmo PR que muda o comportamento
   (RNF-12) — documentação desatualizada é tratada como defeito.
