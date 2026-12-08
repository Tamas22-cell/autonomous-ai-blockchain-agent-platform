# Project Status / Állapot

**Snapshot: 2026-12-08 — cloud MVP, Neon migration and dashboard functional tests completed.** This is a testnet research platform, not a production financial execution system.

## Deployment

| Component | State |
|---|---|
| [FastAPI backend](https://autonomous-ai-blockchain-agent-api-emau.onrender.com) | Render LIVE; readiness HTTP 200 |
| [AXIOM dashboard](https://autonomous-ai-agent-dashboard.onrender.com) | Render; all five dashboard views reviewed |
| [Swagger](https://autonomous-ai-blockchain-agent-api-emau.onrender.com/docs) | Protected agent endpoint tested |
| PostgreSQL | Neon PostgreSQL 18, EU, agentdb |
| Redis | Shared Render Key Value; auth and rate-limit keys namespaced |
| Ethereum | Sepolia, chain ID 11155111, RPC connected; authorization contract configured |
| GitHub Actions | CI #70 passed at last verified code milestone; documentation commits require separate CI confirmation |

## Verified milestones

- Local Anvil authorization and Sepolia contract deployment; owner and agent authorization calls checked.
- Local wallet authentication: nonce issuance, signature verification, replay rejection and temporary test-wallet cleanup. Full live wallet-signature/replay test remains outstanding.
- Readiness now returns HTTP 503 when degraded; Redis rate limiting uses an atomic Lua operation.
- Solidity governance tests cover unauthorized revocation, reauthorization and error selectors.
- Render PostgreSQL custom-format backup and Neon restore preserved agents, alembic_version, audit_events, executions and policies, including indexes, sequences and constraints.
- Initial source/target row counts matched (1, 1, 3, 3, 8 respectively). One additional audit and one execution row written before final cutover were copied to Neon; sequences were synchronized.
- The final Render deployment using the revised external DATABASE_URL configuration went LIVE; health checks returned HTTP 200.
- Research Agent and Multi-Agent both returned successful responses after cutover. Direct Neon queries confirmed executions and audit_events each increased from 4 to 5 to 6.
- Authenticated dashboard audit retrieval displayed all six records, with policy checks passed. Blockchain dashboard reported connected Sepolia RPC and fail-closed policy mode.
- Security Center displayed configured controls as operational; this is not proof of comprehensive security testing.

## Deployment configuration

- Render Blueprint DATABASE_URL is externally managed (sync: false); commit c7a6d2a removes the old fromDatabase linkage.
- Use the direct Neon TLS connection string, with options=-csearch_path%3Dpublic as a query parameter. No real connection string belongs in Git.
- Blueprint auto-sync was paused during cutover. Legacy Render PostgreSQL is retained temporarily for rollback; do not delete it before final cleanup.
- The local backup must remain outside the repository. Never commit database dumps, API keys, wallet keystores or .env files.

## Outstanding work

1. Revoke the legacy Render database temporary external IP access. Review retirement/backup retention before its free-instance expiration.
2. Implement shared dashboard authentication/session management so the API key does not need to be re-entered between pages. Currently it is stored only in component memory; never bundle a live key in frontend code.
3. Complete live wallet-signature/replay and negative authorization tests, restart/persistence tests, and audit hash-chain integrity verification.
4. Shared Redis remains a single point of failure with eviction and no durable persistence; namespace isolation does not replace dedicated production infrastructure.
5. API-key authentication maps to a fixed registered agent. Production identity management, contract ownership governance, and independent security review remain future work.

The verified cloud MVP is usable for read-only research. Do not equate functional tests or green status indicators with production-grade financial security.

## Links

- [Architecture](ARCHITECTURE.md)
- [Sepolia deployment runbook](SEPOLIA_DEPLOY.md)
- [GitHub Actions](https://github.com/Tamas22-cell/autonomous-ai-blockchain-agent-platform/actions)
