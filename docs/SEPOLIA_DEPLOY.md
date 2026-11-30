# Sepolia Deployment

This project should deploy `AgentAuthorization.sol` to Ethereum Sepolia using a Foundry keystore account.

## Security rule

Do **not** commit or paste a raw private key into:

- GitHub
- source files
- `.env`
- shell history
- CI logs

Use a Foundry keystore account instead.

## 1. Build

From the repository root:

```powershell
cd contracts
forge build
```

## 2. Confirm Sepolia RPC

Expected chain ID:

```text
11155111
```

Example:

```powershell
cast chain-id --rpc-url https://ethereum-sepolia-rpc.publicnode.com
```

## 3. Create/import a Foundry keystore account

Use Foundry's wallet/keystore commands locally and keep the keystore password private.

The deployment account must hold enough Sepolia ETH for gas.

## 4. Deploy

From `contracts/`:

```powershell
forge create src/AgentAuthorization.sol:AgentAuthorization --rpc-url $env:ETH_RPC_URL --account $env:FOUNDRY_ACCOUNT --broadcast
```

Record the deployed contract address.

## 5. Configure backend

Set:

```env
CHAIN_ID=11155111
ETH_RPC_URL=https://ethereum-sepolia-rpc.publicnode.com
CONTRACT_ADDRESS=<deployed-address>
```

Then restart the backend.

## 6. Verify

The authorization endpoint should report:

```text
network: Ethereum Sepolia
chain_id: 11155111
contract_address: <deployed-address>
```

The contract owner should match the deployer account.

## 7. Authorize the development agent

Current development agent address:

```text
0x0000000000000000000000000000000000001234
```

Call `authorizeAgent(address)` from the contract owner account only.

Do not enable real financial execution policies. The platform should remain deny-by-default for transfer, swap, signing, deployment, and withdrawal operations.
