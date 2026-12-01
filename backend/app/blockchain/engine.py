import os

from dotenv import load_dotenv
from web3 import Web3

load_dotenv()

DEFAULT_ANVIL_RPC = "http://127.0.0.1:8545"

RPC_URL = os.getenv("ETH_RPC_URL", DEFAULT_ANVIL_RPC)
EXPECTED_CHAIN_ID = int(os.getenv("CHAIN_ID", "31337"))

w3 = Web3(
    Web3.HTTPProvider(
        RPC_URL,
        request_kwargs={"timeout": 15},
    )
)


def _network_name(chain_id: int) -> str:
    if chain_id == 11155111:
        return "Ethereum Sepolia"
    if chain_id == 31337:
        return "Anvil"
    return f"Chain {chain_id}"


def network_status():
    if not w3.is_connected():
        raise ConnectionError("Blockchain RPC unavailable")

    chain_id = w3.eth.chain_id

    if chain_id != EXPECTED_CHAIN_ID:
        raise RuntimeError(
            f"Unexpected blockchain network: {chain_id}"
        )

    return {
        "network": _network_name(chain_id),
        "connected": True,
        "chain_id": chain_id,
        "block_number": w3.eth.block_number,
        "gas_price_gwei": float(
            w3.from_wei(w3.eth.gas_price, "gwei")
        ),
    }
