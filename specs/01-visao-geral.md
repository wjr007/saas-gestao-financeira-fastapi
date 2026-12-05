# 01 — Visão Geral

> Spec-Driven Development (SDD): este documento é a fonte da verdade do
> projeto. O código em `src/` deve implementar exatamente o que está
> especificado aqui e nos documentos `02` a `05`. Qualquer divergência é
> um defeito da implementação, não da especificação.

## 1.1 Objetivo

Construir uma API de demonstração, em Python + FastAPI com Clean
Architecture, para um SaaS de gestão financeira com **catálogo, pedidos e
pagamentos** — o mesmo domínio do projeto prático de System Design para
SaaS com IA da DIO (SaaS de gestão financeira com catálogo, pedidos e
pagamentos).

O objetivo duplo do projeto é:

1. **Demonstrar o Muse como agente de código**: criar um repositório do
   zero, seguindo uma especificação escrita antes do código (SDD) e uma
   arquitetura definida (Clean Architecture).
2. **Servir de referência arquitetural**: um projeto pequeno, mas com as
   camadas separadas corretamente, testável e extensível — base para
   evoluir depois (autenticação, multi-tenant, gateway de pagamento real,
   IA).

## 1.2 Escopo (o que o projeto faz)

- **Catálogo (RF-01 a RF-03):** cadastrar, listar e consultar produtos
  com preço e estoque.
- **Pedidos (RF-04 a RF-07):** criar pedidos a partir de produtos do
  catálogo, com snapshot de preço, baixa de estoque e cancelamento com
  devolução de estoque.
- **Pagamentos (RF-08 a RF-11):** registrar pagamento de um pedido,
  aprovar, recusar e estornar; aprovar o pagamento marca o pedido como
  pago.
- **Observabilidade mínima (RF-12, RF-13):** endpoint de saúde
  (`GET /health`) e healthcheck do banco (`GET /db`).
- **Qualidade (RNF-01 a RNF-12):** Clean Architecture, persistência
  trocável, testes automatizados, CI no GitHub Actions, documentação
  OpenAPI automática, base de conexão com o banco e migrations com
  Alembic, logs/CORS/config por ambiente, documentação viva.
  Persistência em SQLite por padrão (trocável por outro banco sem tocar
  no domínio).
- **Modelo de dados:** DER em `06-der.md` — 4 tabelas (`products`,
  `orders`, `order_items`, `payments`).

## 1.3 Fora de escopo (explicitamente NÃO faz nesta versão)

- Autenticação e autorização (sem login, JWT ou multi-tenant).
- Gateway de pagamento real (Pix, cartão e boleto são apenas métodos
  registrados; nenhum provedor externo é chamado).
- Interface web / frontend.
- Envio de e-mail, webhook ou nota fiscal.
- Cache, filas e mensageria.
- Controle de concorrência no estoque (lock otimista/pessimista) e
  testes de performance/carga.

Ver a lista completa, com motivos, em `02-requisitos.md`, seção 2.3
(`FE-01` a `FE-08`).

## 1.4 Personas

| Persona | Descrição | O que precisa da API |
|---|---|---|
| **Walteir (dono / avaliador)** | Dev de IA e dados, quer avaliar se o agente segue especificação e arquitetura | Código legível, camadas separadas, testes, README claro |
| **Dev backend (consumidor)** | Desenvolvedor que vai evoluir o projeto | Contratos de API estáveis, erros previsíveis, testes |
| **Cliente do SaaS (usuário final)** | Lojista que vende produtos e recebe pagamentos | Catálogo, pedidos e pagamentos consistentes (sem vender sem estoque, sem pagar valor errado) |

## 1.5 Princípios

1. **Spec primeiro:** nenhuma funcionalidade entra no código sem um
   requisito em `02-requisitos.md`.
2. **Clean Architecture:** o domínio não conhece FastAPI, SQLAlchemy nem
   SQLite (ver `03-modelo-dominio.md` e o diagrama no README).
3. **Dinheiro em centavos:** valores monetários são `int` em centavos —
   nunca `float`.
4. **Erros explícitos:** regra de negócio violada retorna erro de domínio
   mapeado para HTTP (ver `04-api.md`); nunca 500 por regra conhecida.
5. **Testes como prova:** cada requisito tem critério de aceitação em
   `05-testes.md` e pelo menos um teste correspondente.
