# FinanceAI Architecture & Implementation Plan

## Architecture

FinanceAI is a TypeScript/React SPA backed by a Python/FastAPI service. GraphQL is the application-data boundary; REST is reserved for health and future receipt uploads. PostgreSQL is the source of truth, SQLAlchemy owns persistence, and authenticated service functions enforce per-user scoping before any calculations or AI context is assembled. Redis is used by Celery for asynchronous work and caching. The AI integration is provider-optional: deterministic, data-backed tools remain useful without an API key, while any model response is constrained to service-returned facts and explicitly labeled estimates.

```mermaid
flowchart LR
  Browser[React + TypeScript + Apollo] -->|HTTPS / GraphQL| API[FastAPI + Strawberry]
  API --> Auth[JWT auth + authorization]
  API --> Services[Finance services]
  Services --> Repos[SQLAlchemy repositories]
  Repos --> DB[(PostgreSQL)]
  API --> Redis[(Redis)]
  Redis --> Celery[Celery workers]
  Services --> AIGateway[AI provider adapter]
  AIGateway --> OpenAI[OpenAI]
```

## Implementation plan

1. **Foundation:** monorepo scaffolding, configuration, SQLAlchemy base/session, normalized core entities, Strawberry/FastAPI endpoint, auth primitives, migration baseline, and tests.
2. **Core finance:** transaction/category services, budgets, goals/contributions, dashboard and analytics calculations, with ownership tests.
3. **Product UI:** responsive Vite/React experience, Apollo GraphQL client, route shell, dashboard, transactions, budgets, goals, and accessible loading/error/empty states.
4. **AI & analytics:** authenticated tool functions, optional OpenAI adapter, categorization/forecasting/anomaly interfaces, insight records and analytics views.
5. **Advanced modules:** investment/debt/recurring/notifications, Celery scheduling and email adapter.
6. **Production readiness:** migrations, Docker, tests, security hardening, observability and deployment documentation.
