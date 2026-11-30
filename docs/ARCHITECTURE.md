# Architecture

## Overview

The platform separates AI reasoning from execution authority.

AI agents can generate research and recommendations, but access to protected actions passes through a security gateway that combines application authentication, database policy, on-chain authorization, rate limiting, auditing, and persistence.

```text
                         +----------------------+
                         |        Client        |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |       FastAPI        |
                         +----------+-----------+
                                    |
                     +--------------+--------------+
                     |                             |
                     v                             v
          +----------------------+       +----------------------+
          | Authentication       |       | Public health/status |
          | X-Agent-API-Key      |       | endpoints            |
          +----------+-----------+       +----------------------+
                     |
                     v
          +----------------------+
          | PostgreSQL agents    |
          | active / disabled    |
          +----------+-----------+
                     |
                     v
          +----------------------+
          | Security Gateway     |
          +----------+-----------+
                     |
        +------------+------------+----------------+----------------+
        |                         |                |                |
        v                         v                v                v
+---------------+       +----------------+ +---------------+ +---------------+
| Redis         |       | Policy Engine  | | Blockchain    | | Audit /       |
| rate limiting |       | PostgreSQL     | | authorization | | Executions    |
+---------------+       +----------------+ +---------------+ +---------------+
                                  |                |
                                  |                v
                                  |       +----------------------+
                                  |       | AgentAuthorization   |
                                  |       | Solidity contract    |
                                  |       +----------------------+
                                  |
                                  v
                         +----------------------+
                         | AI agent execution   |
                         +----------------------+
```

## Components

### FastAPI

Entry point:

```text
backend/app/main.py
```

Responsibilities:

- HTTP API
- request validation
- dependency-based authentication
- routing to security and AI components
- health/status endpoints

### Authentication

```text
backend/app/security/authentication.py
```

Current flow:

1. Reads `X-Agent-API-Key`.
2. Compares it against `AGENT_API_KEY`.
3. Resolves the configured agent address.
4. Checks the `agents` table.
5. Rejects missing or disabled agents.

This is application-level authentication. Wallet-signature authentication is a future hardening step.

### Security gateway

```text
backend/app/security/gateway.py
```

The gateway is the enforcement point for protected agent operations.

Order of operations:

1. Redis rate limit
2. Policy evaluation
3. Audit event
4. Execution persistence
5. HTTP denial if policy fails
6. Agent execution if policy succeeds

Current rate limit:

```text
60 requests / 60 seconds
```

per agent address and action.

### Policy engine

```text
backend/app/security/policy_engine.py
```

Policy decisions are stored in PostgreSQL.

Decision flow:

```text
valid Ethereum address?
        |
        v
active policy exists?
        |
        v
policy allowed?
        |
        v
on-chain agent authorized?
        |
        v
ALLOW
```

Failures return deny decisions. Unknown actions are denied.

### PostgreSQL

Models:

- `Agent`
- `Policy`
- `Execution`
- `AuditEvent`

The database is accessed through SQLAlchemy.

Schema changes are managed by Alembic.

The initial migration creates all four application tables and seeds the default policy set.

### Redis

```text
backend/app/core/redis.py
```

Redis currently provides:

- distributed request counters
- rate-limit TTLs
- health verification

Future uses can include short-lived agent state, caching, nonce storage, and distributed locks.

### Audit layer

```text
backend/app/security/audit.py
```

The audit subsystem maintains tamper-evident records using a SHA-256 hash chain and persists audit events to PostgreSQL.

This provides evidence of ordering and modification detection, but does not yet anchor hashes to an external blockchain or immutable log service.

### AI agents

```text
backend/app/agents/research_agent.py
backend/app/agents/multi_agent.py
```

The research workflow uses OpenAI models.

The multi-agent workflow coordinates specialized reasoning stages, including research/risk/supervision logic.

The platform currently treats AI output as recommendation/analysis. It does not grant the model autonomous financial execution authority.

### Blockchain layer

Smart contract:

```text
contracts/src/AgentAuthorization.sol
```

Capabilities:

- owner-controlled agent authorization
- owner-controlled revocation
- authorization lookup
- authorization/revocation events

Local development uses Anvil.

Current local authorization adapter:

```text
backend/app/blockchain/authorization.py
```

The adapter currently expects:

- RPC: local Anvil
- chain id: `31337`
- compiled ABI from Foundry artifacts
- deployed `AgentAuthorization` contract

The separate blockchain status engine:

```text
backend/app/blockchain/engine.py
```

already checks Ethereum Sepolia using chain id `11155111`.

This means the project is currently in a transitional state:

```text
status/telemetry -> Sepolia-ready
authorization   -> Anvil development configuration
```

Sepolia deployment and environment-driven authorization configuration are the next blockchain milestone.

## Docker architecture

```text
compose.yaml
```

Services:

```text
agent-backend
agent-postgres-compose
agent-redis
```

Internal service communication:

```text
backend -> postgres:5432
backend -> redis:6379
```

Current host mappings:

```text
backend    8002 -> 8001
postgres   5435 -> 5432
redis      6380 -> 6379
```

## CI pipeline

```text
.github/workflows/ci.yml
```

Pipeline:

```text
Checkout
  |
  v
Python 3.14
  |
  v
Foundry
  |
  v
forge build
  |
  v
pip install
  |
  v
alembic upgrade head
  |
  v
pytest
  |
  v
docker build
```

PostgreSQL and Redis run as GitHub Actions service containers.

## Trust boundaries

### Trusted

- server-side environment variables
- PostgreSQL policy state
- configured agent registry
- deployed authorization contract state

### Untrusted

- API request payloads
- agent/model output
- arbitrary Ethereum addresses
- unknown policy action names
- unavailable external dependencies

The security design is fail-closed wherever practical.

## Current limitations

- API-key authentication maps to a fixed development agent address.
- Blockchain authorization adapter is hardcoded to Anvil.
- Sepolia authorization contract is not yet deployed/wired.
- No wallet-signature challenge/nonce authentication.
- No frontend.
- No production cloud deployment.
- No external immutable audit anchoring.
- Monitoring/metrics are minimal.

## Next architecture milestone

The recommended next blockchain transition is:

```text
Anvil-only authorization
        |
        v
Environment-driven authorization adapter
        |
        v
Deploy AgentAuthorization.sol to Sepolia
        |
        v
Set CONTRACT_ADDRESS + ETH_RPC_URL
        |
        v
Integration test against Sepolia
```

After that, wallet-signature authentication can replace the current fixed development identity model.
