[![AXIOM — Open live dashboard](e510b7f0-edfa-463d-b5d4-f97ec6addd43.png)](https://autonomous-ai-agent-dashboard.onrender.com)

[**Launch live dashboard**](https://autonomous-ai-agent-dashboard.onrender.com)

# Autonomous AI Blockchain Agent Platform

**FastAPI · React / TypeScript · AI agents · Ethereum / Foundry · Neon PostgreSQL · Redis · Docker · GitHub Actions · Render**

A cloud-hosted prototype for **controlled AI-agent execution** with policy enforcement, blockchain authorization, and auditable execution. Financial execution actions are **denied by default**; the platform is not an autonomous trading or transaction-signing system.

> **Current milestone (2026-12-08):** Render-hosted AXIOM dashboard and backend operational. PostgreSQL migrated to Neon; both cloud agent workflows successfully executed and persisted new audit/execution records. Sepolia RPC connected and authorization contract configured. [Project status](docs/PROJECT_STATUS.md) documents verification and remaining limitations.

## Live applications

| Component | Link |
|---|---|
| Dashboard | https://autonomous-ai-agent-dashboard.onrender.com |
| Cloud API | https://autonomous-ai-blockchain-agent-api-emau.onrender.com |
| Cloud Swagger | https://autonomous-ai-blockchain-agent-api-emau.onrender.com/docs |
| Health | https://autonomous-ai-blockchain-agent-api-emau.onrender.com/health/ready |
| GitHub Actions | https://github.com/Tamas22-cell/autonomous-ai-blockchain-agent-platform/actions |

The dashboard displays infrastructure status from actual API responses. Protected agent workflows require authentication, active registration and on-chain policy authorization. Both research and multi-agent workflows passed the cloud functional test on 2026-12-08.

## Implemented modules

- **Backend:** FastAPI, structured request logging, health/readiness endpoints.
- **AI:** Research Agent and multi-agent workflow implementations.
- **Security:** `X-Agent-API-Key` or wallet-signature session auth, active-agent registration, deny-by-default policy engine, Redis rate limiting, on-chain authorization.
- **Audit:** PostgreSQL events, authenticated paginated audit endpoint, hash-linked local development audit log.
- **Blockchain:** `AgentAuthorization.sol`, Foundry builds and tests, Anvil local deployment; configurable RPC and chain ID.
- **Infrastructure:** Alembic migrations, PostgreSQL, Redis, Docker Compose, GitHub Actions, Render.
- **Frontend:** React + TypeScript + Tailwind dashboard (overview, agents, blockchain, security, audit logs).

## API overview

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness |
| GET | `/health/ready` | Database and Redis readiness |
| GET | `/api/v1/system/readiness` | Dashboard readiness |
| GET | `/health/redis` | Redis check |
| GET | `/api/v1/blockchain/status` | Network and infrastructure status |
| GET | `/api/v1/blockchain/authorization/{address}` | Check agent authorization |
| GET | `/api/v1/auth/nonce/{address}` | Create wallet-signature challenge |
| POST | `/api/v1/auth/verify` | Verify signature / issue session |
| POST | `/api/v1/agents/research` | Protected research workflow |
| POST | `/api/v1/agents/multi` | Protected multi-agent workflow |
| POST | `/api/v1/security/evaluate` | Protected policy evaluation |
| GET | `/api/v1/audit/events` | Protected, paginated database audit events |

Protected API-key requests send `X-Agent-API-Key`; wallet sessions use `Authorization: Bearer <token>`. Never commit or publish live credentials.

Research request payload:

```json
{"query":"What is Ethereum blockchain?"}
```

A correct payload alone does **not** bypass authentication, agent registration, or on-chain policy.

## Quick start (local)

Requirements: Python 3.14, Docker Compose, Foundry, Node.js 24.

```powershell
Copy-Item .env.example .env
docker compose up --build -d
python -m alembic upgrade head
python -m uvicorn backend.app.main:app --reload --port 8000
```

Configure `.env` for your environment. Do **not** paste live credentials into issues, pull requests, or chat messages. The Docker Compose backend port may be different from a manually started Uvicorn instance; see `compose.yaml`.

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Use `frontend/.env.example` for the frontend API URL; **never** place secret API keys in `VITE_*` environment variables or browser-bundled source.

### Local smart contract

```powershell
cd contracts
forge build
forge test
```

The development chain is Anvil (`31337`). Start it from the repository root with `.\\scripts\\start-anvil.ps1`; this saves local chain state under `.local/anvil/` and deploys/authorizes the development contract on the first run. Stop it with `.\\scripts\\stop-anvil.ps1`. The state directory is ignored by Git. The **cloud** backend uses Ethereum Sepolia (`11155111`) with a deployed authorization contract. The dashboard reported a connected RPC and displayed the contract address. Full cloud wallet-signature/replay testing remains outstanding.

See [Sepolia deployment runbook](docs/SEPOLIA_DEPLOY.md) before any testnet rollout.

## Tests and CI

- `pytest -q`: backend tests
- `cd contracts && forge test`: Solidity tests
- `cd frontend && npm run build`: frontend TypeScript check and Vite build
- GitHub Actions runs PostgreSQL/Redis services, Alembic, Python tests, Foundry build, Docker build, and frontend build on commits.

**Passing CI ≠ production readiness.** The status document records outstanding integration/security checks.

## Cloud storage and migration

- Backend and dashboard: Render (Frankfurt).
- Primary database: Neon PostgreSQL 18; database `agentdb` in the EU region.
- `DATABASE_URL` is an externally managed secret (`sync: false` in `render.yaml`). Use a direct TLS connection with `options=-csearch_path%3Dpublic` appended as a URL query parameter.
- Migration preserved all five tables, constraints, indexes and sequences. Initial counts were reconciled, including two records written before the final cutover. After cutover, both agent workflows increased audit and execution counts from four to six; the dashboard retrieved six audit records.
- Legacy Render PostgreSQL is retained temporarily as a rollback source; its temporary external access must be revoked. Blueprint auto-sync is paused. Never commit connection URLs or database dumps.

## Repository map

```text
backend/         FastAPI, agents, security, blockchain integration
backend/tests/   Python tests
contracts/       Solidity and Foundry tests
frontend/        React + TypeScript dashboard
migrations/      Alembic schema
docs/            Architecture, Sepolia, project status
.github/workflows/ci.yml
render.yaml
compose.yaml
Dockerfile
```

## Security and project boundaries

Policies allow read-only analysis operations (`research`, `risk_analysis`, `read_blockchain`) and block `transfer`, `swap`, `sign_transaction`, `deploy_contract`, and `withdraw`. On-chain authorization is checked before protected agent execution.

The Render deployment uses a **shared Redis instance** with application-specific auth and rate-limit key namespaces. Dedicated Redis and durable session infrastructure remain recommended for production. Rotate exposed credentials before broader public use. Never upload `.env`, keystores, recovery phrases, real private keys, or cloud secrets.

Documentation: [Architecture](docs/ARCHITECTURE.md) · [Project status](docs/PROJECT_STATUS.md) · [Sepolia deployment](docs/SEPOLIA_DEPLOY.md).
