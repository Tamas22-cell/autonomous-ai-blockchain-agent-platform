# Autonomous AI Blockchain Agent Platform

Cloud-native platform for controlled AI-agent execution with blockchain authorization, policy enforcement, audit logging, PostgreSQL persistence, Redis rate limiting, Docker, and CI.

## Current status

The project currently includes:

- FastAPI backend
- OpenAI-powered research agent
- Multi-agent workflow
- API-key authentication
- PostgreSQL-backed agent registry
- PostgreSQL-backed policy engine
- On-chain agent authorization
- Fail-closed security decisions
- Redis rate limiting
- Tamper-evident audit logging
- Execution persistence
- Foundry smart contracts and tests
- Alembic database migrations
- Docker Compose stack
- GitHub Actions CI

Financial execution actions are intentionally blocked by policy. The platform currently provides analysis/recommendation workflows and does not autonomously sign or execute financial transactions.

## Architecture

```text
Client
  |
  v
FastAPI
  |
  +--> API-key authentication
  |       |
  |       +--> PostgreSQL agent registry
  |
  +--> Security gateway
  |       |
  |       +--> Redis rate limit
  |       +--> PostgreSQL policy engine
  |       +--> Blockchain authorization
  |       +--> Audit log
  |       +--> Execution persistence
  |
  +--> AI agents
  |       |
  |       +--> Research agent
  |       +--> Multi-agent workflow
  |
  +--> Blockchain layer
          |
          +--> AgentAuthorization.sol
          +--> Foundry / Anvil
```

Detailed architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Main API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Platform status |
| GET | `/health` | Backend health |
| GET | `/health/redis` | Redis health |
| POST | `/api/v1/agents/research` | Research agent |
| POST | `/api/v1/agents/multi` | Multi-agent workflow |
| GET | `/api/v1/blockchain/status` | Blockchain RPC status |
| GET | `/api/v1/blockchain/authorization/{address}` | Agent authorization check |
| POST | `/api/v1/security/evaluate` | Policy evaluation |

Protected agent endpoints expect:

```http
X-Agent-API-Key: <your-key>
```

## Security model

The platform uses layered authorization:

1. API key must be valid.
2. Agent must exist in PostgreSQL and be active.
3. Redis rate limit must allow the request.
4. Requested action must exist as an active policy.
5. Policy must allow the action.
6. Agent must be authorized on-chain.
7. Every decision is audited and persisted.

The policy engine defaults to deny when an action is unknown or a dependency cannot be verified.

### Default policies

Allowed:

- `research`
- `risk_analysis`
- `read_blockchain`

Blocked:

- `transfer`
- `swap`
- `sign_transaction`
- `deploy_contract`
- `withdraw`

## Local development

### Requirements

- Python 3.14
- Docker / Docker Compose
- Foundry
- Git

### Environment

Create `.env` from `.env.example` and configure at minimum:

```env
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5-mini
AGENT_API_KEY=
DATABASE_URL=
REDIS_URL=
ETH_RPC_URL=
CONTRACT_ADDRESS=
```

Never commit `.env`, private keys, wallet secrets, or production credentials.

### Docker stack

```bash
docker compose up --build
```

Current host ports:

- Backend: `8002`
- PostgreSQL: `5435`
- Redis: `6380`

Health checks:

```text
http://127.0.0.1:8002/health
http://127.0.0.1:8002/health/redis
```

## Database

Alembic manages the application schema.

```bash
python -m alembic upgrade head
```

Tables:

- `agents`
- `policies`
- `executions`
- `audit_events`

The initial migration also seeds the default security policies.

## Smart contracts

The authorization contract is:

```text
contracts/src/AgentAuthorization.sol
```

Run Solidity tests:

```bash
cd contracts
forge test
```

Build contract artifacts:

```bash
forge build
```

The current authorization adapter is configured for local Anvil development. The blockchain status engine already supports Ethereum Sepolia RPC checks, but Sepolia contract deployment and production authorization wiring are still pending.

## Tests

Python tests:

```bash
pytest -q
```

CI currently performs:

1. PostgreSQL service startup
2. Redis service startup
3. Python setup
4. Foundry setup
5. Solidity build
6. Python dependency installation
7. Alembic migration
8. Pytest
9. Docker image build

## Repository structure

```text
backend/
  app/
    agents/
    blockchain/
    core/
    models/
    security/
  tests/

contracts/
  src/
  test/

migrations/
docs/
.github/workflows/
Dockerfile
compose.yaml
```

## Roadmap

Next major milestones:

- Sepolia deployment of `AgentAuthorization.sol`
- Environment-driven blockchain authorization adapter
- Wallet-signature authentication with nonce/replay protection
- Expanded integration tests
- Frontend
- Cloud deployment
- Monitoring and observability
- Production secret management
- Security hardening

## Safety boundary

This repository is designed around controlled agent execution. Financial transaction execution remains denied by default. Any future signing or transaction capability should require explicit authorization, isolated key management, strong replay protection, and separate production security review.
