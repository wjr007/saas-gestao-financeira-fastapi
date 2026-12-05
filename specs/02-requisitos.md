# 02 — Requisitos

IDs estáveis: **RF** = requisito funcional, **RNF** = requisito não
funcional. O relatório final do projeto lista, para cada requisito, onde
ele está implementado e testado.

## Como ler: RF × RNF

Não confundir as duas categorias — elas respondem a perguntas
diferentes, e um requisito de uma categoria nunca substitui um da outra:

- **Requisitos Funcionais (RF)** — **o que o sistema faz.** São
  comportamentos observáveis pelo usuário da API: cadastrar produto,
  criar pedido, registrar pagamento, responder `GET /health`. Cada RF
  tem um endpoint (ou mais de um) e um critério de aceitação testável
  em `specs/05-testes.md`. Nesta versão: **RF-01 a RF-13**.
- **Requisitos Não Funcionais (RNF)** — **como o sistema deve se
  comportar** enquanto faz isso. São qualidades e restrições
  transversais: Clean Architecture (RNF-01), persistência trocável
  (RNF-02), validação e erros previsíveis (RNF-04, RNF-05), testes e CI
  (RNF-07, RNF-08), base de conexão e migrations (RNF-09, RNF-10),
  logs/CORS/config (RNF-11) e documentação viva (RNF-12). Um RNF não
  é uma funcionalidade — não existe endpoint "de Clean Architecture",
  mas todo RF deve ser entregue respeitando todos os RNFs. Nesta
  versão: **RNF-01 a RNF-12**.

O que **não** será implementado nesta versão não é um RNF: está na
seção **2.3 — Fora de escopo**, com códigos `FE-01` a `FE-08`, cada um
com motivo e o que fazer no lugar. Nada da seção 2.3 deve ser
implementado "por iniciativa" — se um dia entrar no escopo, vira RF
ou RNF novo, com ID novo, e só então entra no código.

O DER (Diagrama Entidade-Relacionamento) que sustenta estes requisitos
está em [`06-der.md`](06-der.md); o modelo de domínio está em
[`03-modelo-dominio.md`](03-modelo-dominio.md).

## 2.1 Requisitos funcionais

### Catálogo

| ID | Requisito | Critério de aceitação |
|---|---|---|
| RF-01 | Cadastrar produto com nome, descrição (opcional), preço em centavos e estoque inicial | `POST /products` retorna `201` com o produto criado e `id` gerado; preço deve ser `> 0`; estoque `>= 0` |
| RF-02 | Listar produtos cadastrados | `GET /products` retorna a lista; inclui produtos ativos e inativos |
| RF-03 | Consultar um produto por id | `GET /products/{id}` retorna `200` com o produto; id inexistente retorna `404` com `code=NOT_FOUND` |

### Pedidos

| ID | Requisito | Critério de aceitação |
|---|---|---|
| RF-04 | Criar pedido com 1 ou mais itens (produto + quantidade) | `POST /orders` retorna `201`; `total_cents` é a soma de `quantidade × preço` de cada item; status inicial `created` |
| RF-05 | Congelar o preço no pedido (snapshot) | O preço unitário gravado no item do pedido é o preço do produto **no momento da criação**, mesmo que o produto mude de preço depois |
| RF-06 | Baixar estoque na criação do pedido | O estoque de cada produto é reduzido na quantidade pedida; se qualquer item não tiver estoque suficiente, **nenhum** pedido é criado e nenhum estoque é baixado (operação atômica) |
| RF-07 | Cancelar pedido e devolver estoque | `POST /orders/{id}/cancel` muda o status para `cancelled` e devolve o estoque; só pedidos `created` podem ser cancelados; pedido `paid` ou já `cancelled` retorna `409` com `code=BUSINESS_RULE` |

### Pagamentos

| ID | Requisito | Critério de aceitação |
|---|---|---|
| RF-08 | Registrar pagamento de um pedido | `POST /orders/{id}/payments` retorna `201` com status inicial `pending`; método deve ser `pix`, `credit_card` ou `boleto` |
| RF-09 | Valor do pagamento deve ser exatamente o total do pedido | Valor diferente do total retorna `409` com `code=BUSINESS_RULE` e nenhum pagamento é registrado |
| RF-10 | Aprovar pagamento marca o pedido como pago | `POST /payments/{id}/approve` muda o pagamento para `approved` e o pedido para `paid`; só pagamentos `pending` podem ser aprovados |
| RF-11 | Recusar e estornar pagamentos | `POST /payments/{id}/decline` muda para `declined`; `POST /payments/{id}/refund` só é permitido para pagamento `approved` e muda para `refunded` (o pedido volta para `created`); transições inválidas retornam `409` |

### Observabilidade

| ID | Requisito | Critério de aceitação |
|---|---|---|
| RF-12 | Endpoint de saúde | `GET /health` retorna `200` com `{"status": "ok"}` sem depender do banco |
| RF-13 | Healthcheck do banco | `GET /db` retorna `200` com `{"status": "ok", "database": "<dialeto>"}` quando a conexão funciona (executa `SELECT 1`); retorna `503` com `code=DB_UNAVAILABLE` quando a conexão falha |

## 2.2 Requisitos não funcionais

| ID | Requisito | Como é atendido / verificado |
|---|---|---|
| RNF-01 | **Clean Architecture** — o domínio não depende de frameworks | `src/domain/` não importa `fastapi`, `sqlalchemy` nem `pydantic`; verificado por teste de arquitetura em `tests/test_architecture.py` |
| RNF-02 | **Persistência trocável** — trocar o banco não exige mudar domínio nem casos de uso | Repositórios são interfaces no domínio; a implementação SQLAlchemy vive em `src/infrastructure/` |
| RNF-03 | **SQLite por padrão** | Sem configuração, a API usa `sqlite:///./app.db`; `DATABASE_URL` permite outro banco |
| RNF-04 | **Validação na borda** | FastAPI/Pydantic valida tipos e limites; dados inválidos retornam `422` |
| RNF-05 | **Erros previsíveis** | Todo erro tem corpo `{"detail": ..., "code": ...}`; `404` para inexistente, `409` para regra de negócio, `422` para validação |
| RNF-06 | **Documentação automática** | OpenAPI/Swagger em `/docs` gerado pelo FastAPI a partir dos schemas |
| RNF-07 | **Testes automatizados** | `pytest` cobre casos de uso de pedido e pagamento e os endpoints; `pytest` deve passar em CI |
| RNF-08 | **CI** | GitHub Actions executa `pytest` a cada push e pull request na branch `main` |
| RNF-09 | **Base de conexão com o banco** — configuração centralizada em `src/infrastructure/database/` | Engine e sessão criados a partir de `DATABASE_URL` (`SQLite` por padrão, Postgres pronto via variável de ambiente); sessão por request (dependência `get_db` do FastAPI, aberta e fechada por request) |
| RNF-10 | **Migrations com Alembic** | Schema versionado em `alembic/versions/`; migration inicial `0001` cria `products`, `orders`, `order_items` e `payments`; `alembic upgrade head` aplica |
| RNF-11 | **Backend base configurável** — logs, CORS e config por ambiente | `src/config.py` lê variáveis de ambiente (`ENV`, `LOG_LEVEL`, `CORS_ORIGINS`, `DATABASE_URL`); logs estruturados por request; CORS configurável (em dev, permite tudo) |
| RNF-12 | **Documentação viva** — spec e docs acompanham o código | `specs/` é a fonte da verdade; `docs/` documenta arquitetura, banco, backend, regras e pipeline; `docs/tarefas.md` lista as tarefas executadas ligadas aos requisitos; quando o código mudar, spec e docs são atualizados juntos |

## 2.3 Fora de escopo — o que NÃO será implementado nesta versão

Estes itens **não** são requisitos (nem RF, nem RNF) e **não** devem
ser implementados nesta versão. Cada um tem um código `FE-*`, um
motivo e o que fazer no lugar. Se um deles for pedido no futuro, ele
entra como requisito novo (RF ou RNF, com ID novo) — nunca como
implementação silenciosa.

| ID | Item fora de escopo | Motivo | No lugar disso |
|---|---|---|---|
| FE-01 | Autenticação e autorização (login, JWT, sessões) | Demo sem usuários; adicionaria superfície de segurança sem requisito que a justifique | Qualquer cliente pode chamar qualquer endpoint; validar identidade no cliente, se necessário |
| FE-02 | Multi-tenant (várias lojas/empresas isoladas) | Não há entidade de tenant no DER (`06-der.md`); exigiria coluna `tenant_id` em todas as tabelas | Uma única loja; segregar por instância/banco, se necessário |
| FE-03 | Gateway de pagamento real (Pix, cartão, boleto via provedor) | Chamaria provedor externo com dinheiro real; fora do objetivo da demo | Métodos `pix` / `credit_card` / `boleto` são apenas registrados (RF-08); aprovação/estorno são transições de estado locais (RF-10, RF-11) |
| FE-04 | Frontend / interface web | O produto desta versão é a API; UI é outro projeto | Consumir a API via `/docs` (Swagger) ou via cliente HTTP |
| FE-05 | E-mail, webhook e nota fiscal | Efeitos externos sem requisito, sem provedor e sem teste definido | Registrar o evento no log e expor o estado via API; o consumidor consulta o pedido/pagamento |
| FE-06 | Cache, filas e mensageria | Complexidade operacional sem requisito de performance que a exija | Leitura direta do banco; paginação futura, se houver requisito de volume |
| FE-07 | Controle de concorrência no estoque (lock otimista/pessimista) | Dois pedidos simultâneos podem disputar o último item; aceitar o risco é uma decisão documentada, não um bug escondido | Validar estoque antes de baixar (RN-04) e documentar a limitação em `docs/regras.md`; se entrar no escopo, vira RNF novo com teste de concorrência |
| FE-08 | Testes de performance / carga | Sem meta de latência ou throughput definida; sem ambiente de carga | Testes funcionais em `specs/05-testes.md`; medir só quando houver meta (RNF novo) |

> Atenção: "fora de escopo" não é sinônimo de "não funcional". Os
> RNFs (seção 2.2) **são** requisitos e **estão** implementados e
> verificados. Os itens FE-01 a FE-08 **não** são requisitos e **não**
> estão implementados — e é intencional.
