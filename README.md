# FinanceAI

**FinanceAI** is a personal finance workspace for understanding recorded income, expenses, budgets, and savings goals—with a conversational assistant grounded in the authenticated user’s own data. This repository begins as a phased monorepo implementation; see **Current implementation and limitations** before treating it as production-ready.

## Product overview

- A responsive dashboard with live balance, income, expenses, savings rate, spending mix, six-month cash-flow trends, budgets, recent transactions, and savings goals.
- Secure registration/login with Argon2 password hashing, short-lived JWT access tokens, hashed rotating refresh tokens, and per-user authorization.
- Exact decimal financial amounts (`NUMERIC(19,4)` in PostgreSQL); values are serialized as strings in GraphQL.
- Transaction create/edit/delete, search and type filtering, categories, budget tracking, savings goals, and contributions.
- Financial analytics and an optional OpenAI adapter. Without credentials, the assistant uses deterministic answers based on retrieved records; it never invents transaction totals.
- PostgreSQL, Redis, and Celery Docker Compose services; Alembic migration entry point.

## Technology

| Area | Stack |
| --- | --- |
| Web | React 18, TypeScript, Vite, Tailwind CSS, React Router, Apollo Client, Recharts, React Hook Form, Zod, Lucide |
| API | Python 3.12, FastAPI, Strawberry GraphQL, SQLAlchemy 2, Alembic, Pydantic Settings |
| Data / jobs | PostgreSQL, Redis, Celery |
| Security | JWT, Argon2, user-scoped services, environment-based configuration |
| AI | Controlled data-retrieval tools, optional OpenAI chat completion adapter |

## Architecture

```mermaid
flowchart LR
  Web[React + Apollo Client] -->|GraphQL / Bearer JWT| API[FastAPI + Strawberry]
  API --> Auth[JWT authentication]
  API --> Services[Finance and AI services]
  Services --> ORM[SQLAlchemy repositories / ORM]
  ORM --> DB[(PostgreSQL)]
  API --> Cache[(Redis)]
  Cache --> Worker[Celery worker]
  Services --> Tools[Permission-checked AI tools]
  Tools --> Provider{OpenAI configured?}
  Provider -->|Yes| OpenAI[OpenAI API]
  Provider -->|No / unavailable| Local[Grounded deterministic response]
```

The planned phases and boundaries are described in [ARCHITECTURE.md](ARCHITECTURE.md).

## Local setup with Docker

1. Install Docker Desktop with Compose support.
2. Copy `.env.example` to `.env`. Replace the local database password and JWT secret with random values. Do not commit `.env`.
3. From the repository root, start the services with Docker Compose. Compose applies the Alembic migration before serving the API. Open `http://localhost:8080`; API health is at `http://localhost:8000/health` and GraphQL at `http://localhost:8000/graphql`.
4. OpenAI is optional. Set `OPENAI_API_KEY` in `.env` to enable provider-assisted answers. Without it, the deterministic data-backed assistant remains available.

For frontend-only development, install dependencies in `frontend/`, copy `frontend/.env.example` to `frontend/.env`, then run the Vite development server. For backend-only development, use Python 3.12+, install `backend/requirements.txt`, set `DATABASE_URL`, `JWT_SECRET`, `REDIS_URL`, and `CORS_ORIGINS`, apply migrations from `backend/`, then run `uvicorn app.main:app --reload` from that directory.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Local Compose database; set non-default values |
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection string |
| `JWT_SECRET` | Signing key; use a high-entropy secret from a secret manager in production |
| `ACCESS_TOKEN_MINUTES`, `REFRESH_TOKEN_DAYS` | Token lifetime configuration |
| `REDIS_URL` | Redis connection for Celery |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Optional AI provider configuration |
| `CORS_ORIGINS` | Comma-separated allowed browser origins |
| `VITE_GRAPHQL_URL` | GraphQL URL baked into the frontend build |

## Database overview

UUID primary keys, foreign keys, created/updated timestamps, indexes, and monetary `NUMERIC` columns are used. The initial schema defines the requested entities: users and profiles, accounts, transactions/categories, budgets and budget categories, savings goals/contributions, investments and investment transactions, debts and debt payments, recurring transactions, notifications, AI conversations/messages, financial insights, and refresh tokens. User-owned operational records include `user_id` or belong to an owned parent. Investment valuations are manually entered; no live market price is implied.

Migrations are managed through Alembic (`backend/migrations`). The first revision establishes the initial schema from SQLAlchemy metadata. Do not use `create_all` as a production migration strategy.

## GraphQL API

The endpoint is `/graphql`; application data operations use Strawberry GraphQL. Include `Authorization: Bearer <access-token>` for user-scoped fields. Amount inputs/outputs are decimal strings, never floating-point values.

Implemented query fields: `me`, `dashboard`, `transactions`, `categories`, `budgets`, `savingsGoals`, `financialAnalytics`, `expenseCategories`.

Implemented mutation fields: `register`, `login`, `refreshToken`, `logout`, `createTransaction`, `updateTransaction`, `deleteTransaction`, `createBudget`, `createSavingsGoal`, `addSavingsContribution`, and `askFinancialAssistant`.

Resolvers delegate to auth/finance/AI services. Transaction lists are bounded and paginated with `limit`/`offset`; search, type, and sort filters are supported. Add schema documentation and client-generated operations as the API surface grows.

Example dashboard operation:

```graphql
query Overview {
  dashboard {
    totalBalance
    totalIncome
    totalExpenses
    monthlySavings
    savingsRate
    budgetAmount
    budgetUtilization
    transactionCount
  }
  financialAnalytics(months: 6) { month income expenses }
}
```

## Testing

- Backend: from `backend/`, run `pytest`. Service tests use isolated SQLite and cover decimal calculations, password hashing, savings contributions, and transaction ownership isolation.
- Frontend: from `frontend/`, run `npm install`, `npm test`, and `npm run build`. Vitest and React Testing Library cover the landing experience; add operation-level and form integration tests as coverage expands.

## Deployment notes

### Vercel + Render + Neon / Supabase

- Deploy `frontend/` to Vercel with `VITE_GRAPHQL_URL` set to the HTTPS GraphQL endpoint. This is a build-time variable. Configure SPA rewrites if required by the Vercel project settings.
- Deploy `backend/` as a Render Docker web service. Configure the production `DATABASE_URL`, a strong `JWT_SECRET`, `REDIS_URL`, exact `CORS_ORIGINS`, and optional OpenAI key in Render’s secret/environment settings. Run `alembic upgrade head` as a release/pre-deploy command, not on every concurrently starting application process.
- Use Neon or Supabase PostgreSQL with TLS and backups; configure a managed Redis provider for Celery. Restrict database/network access and rotate secrets.
- Configure HTTPS, monitoring, backups/restore tests, request limits, security review, email delivery, and incident procedures before real user data is accepted.
