# Deploy no Render (plano grátis)

Como publicar a API para visualizar online.

## O que é publicado

A API FastAPI (`src/main.py`), sem frontend. Depois de publicada, a
visualização é a documentação interativa (Swagger) em:

```
https://<nome-do-servico>.onrender.com/docs
```

Lá dá para testar os endpoints: produtos, pedidos e pagamentos, além de
`GET /health` e `GET /db`.

## Pré-requisitos

- Repositório completo no GitHub: `wjr007/saas-gestao-financeira-fastapi`
  (todos os 52 arquivos; o deploy falha sem `src/main.py`).
- Conta no Render (grátis). Criar em https://render.com com a conta do
  GitHub `wjr007`, para o Render enxergar o repositório.

## Passos no Render

1. No Render, **New + → Web Service**.
2. Conectar o repositório `wjr007/saas-gestao-financeira-fastapi` (branch `main`).
3. O Render detecta o `render.yaml` na raiz e preenche sozinho:
   - Runtime: Python
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`
   - Plano: Free
4. Criar o serviço e aguardar o primeiro deploy (alguns minutos; o plano
   grátis pode demorar na primeira subida e "dormir" após inatividade —
   a primeira requisição depois disso pode levar ~1 minuto).
5. Abrir a URL do serviço + `/docs` e testar `GET /health`.

## Limitações do plano grátis

- **Banco efêmero:** o `DATABASE_URL` padrão é SQLite (`app.db`) e o disco
  do plano grátis não persiste entre redeploys/restarts — os dados de
  teste somem. Para persistir, crie um Postgres no Render e ajuste a
  variável `DATABASE_URL` no serviço.
- **Sleep:** o serviço dorme após inatividade; a primeira chamada acorda
  o serviço e pode demorar.
- **Sem migrações automáticas:** o `lifespan` da API cria as tabelas com
  `init_db()`; em produção o recomendado é rodar Alembic
  (`alembic upgrade head`).
