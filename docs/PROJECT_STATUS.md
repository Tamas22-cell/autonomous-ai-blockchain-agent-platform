# Project Status / Állapot

**Snapshot:** 2026-12-01 — first working platform version (MVP), with known limitations.

## Published services

| Component | State | URL / details |
|---|---|---|
| FastAPI backend | Deployed on Render | https://autonomous-ai-blockchain-agent-api-emau.onrender.com |
| Swagger/OpenAPI | Public documentation endpoint | https://autonomous-ai-blockchain-agent-api-emau.onrender.com/docs |
| React + TypeScript frontend | Deployed on Render | https://autonomous-ai-agent-dashboard.onrender.com |
| PostgreSQL | Connected through the cloud backend | Render managed database |
| Redis | Connected through the cloud backend | **Shared** Render Key Value instance; separate namespacing recommended before production |
| GitHub Actions | Last checked workflow green | Python tests, Foundry build, Docker image build, React TypeScript build |

## Functionality included in repository

- Research and multi-agent workflow implementations
- API-key authentication and wallet-signature nonce/session authentication
- PostgreSQL agent registry, policy checks and execution records
- Redis-backed sessions and rate limiting
- Audit events persisted to PostgreSQL, read via authenticated paginated endpoint
- Hash-linked local JSONL audit log (not a globally immutable ledger; the local file alone is **not** a production-integrity guarantee)
- Foundry `AgentAuthorization.sol` contract and Solidity tests
- Network status, blockchain authorization, Swagger documentation and React dashboard

## Verified local development milestone

The local Anvil chain (chain ID `31337`) ran with deployed contract:

`0x5FbDB2315678afecb367f032d93F642f64180aa3`

The development agent `0x0000000000000000000000000000000000001234` was authorized; both direct `cast call` and Python Web3 checks returned `true`. Local FastAPI authorization endpoint returned `authorized: true`. The local Redis check later returned HTTP 200 / `connected: true`.

**Important:** Anvil state is ephemeral unless deliberately persisted. The local deployment is **not** a Sepolia deployment, and Render cannot access localhost Anvil.

## Not yet verified / limitations

1. **Sepolia authorization contract has not been deployed/configured.** The cloud backend targets Sepolia; secure agent execution must remain fail-closed until on-chain authorization is available.
2. **Research and multi-agent end-to-end execution in current cloud deployment are not verified.** A local Swagger test previously returned HTTP 401 before the user reported resolving API-key configuration. Do not equate an HTTP 200 health check with successful research execution.
3. **Wallet onboarding, production audit integrity, and full cross-service integration/security test coverage** need work before a production-grade launch.
4. **Redis resource is shared** with an unrelated project. Namespace all keys or provision a dedicated instance before production.
5. The public Swagger interface documents the APIs. **Never** enter, store, paste, or commit live secrets in this repository.
6. Development API-key auth identifies a fixed registered development agent address; do not treat it as production tenant identity management.
7. Local files edited in VS Code (including `.env`) are **not automatically synchronized** into GitHub merely because files with the same names exist in this repository.

## Safe next steps (future work, not part of this snapshot)

- Deploy/verify contract on Sepolia **using test ETH and a dedicated secure Foundry keystore**, then configure Render's `CONTRACT_ADDRESS`.
- Verify cloud agent execution + audit records with appropriate registered agent and authorized wallet.
- Add a dedicated Redis namespace, more integration tests, and a production-grade authorization model.
- Rotate any exposed API key **before** broader public use. No real private keys or seed phrases belong in the repository.

## Links

- [Architecture](ARCHITECTURE.md)
- [Sepolia deployment runbook](SEPOLIA_DEPLOY.md)
- [GitHub Actions](https://github.com/Tamas22-cell/autonomous-ai-blockchain-agent-platform/actions)
