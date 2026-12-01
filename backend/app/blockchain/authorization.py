import json
import os
from pathlib import Path

from dotenv import load_dotenv
from web3 import Web3

load_dotenv()

DEFAULT_ANVIL_RPC = "http://127.0.0.1:8545"
DEFAULT_ANVIL_CONTRACT = "0x5FbDB2315678afecb367f032d93F642f64180aa3"

RPC_URL = os.getenv("ETH_RPC_URL", DEFAULT_ANVIL_RPC)
EXPECTED_CHAIN_ID = int(os.getenv("CHAIN_ID", "31337"))
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS") or (
    DEFAULT_ANVIL_CONTRACT if EXPECTED_CHAIN_ID == 31337 else ""
)

w3 = Web3(
    Web3.HTTPProvider(
        RPC_URL,
        request_kwargs={"timeout": 15},
    )
)

ROOT = Path(__file__).resolve().parents[3]
ARTIFACT = ROOT / "contracts/out/AgentAuthorization.sol/AgentAuthorization.json"


def _network_name(chain_id: int) -> str:
    if chain_id == 11155111:
        return "Ethereum Sepolia"
    if chain_id == 31337:
        return "Anvil"
    return f"Chain {chain_id}"


def _load_abi():
    if not ARTIFACT.exists():
        raise RuntimeError(
            "Contract artifact missing. Run 'forge build' in contracts/."
        )

    with ARTIFACT.open(encoding="utf-8") as file:
        return json.load(file)["abi"]


def _get_contract():
    if not CONTRACT_ADDRESS:
        raise RuntimeError("CONTRACT_ADDRESS is not configured")

    if not Web3.is_address(CONTRACT_ADDRESS):
        raise RuntimeError("CONTRACT_ADDRESS is invalid")

    return w3.eth.contract(
        address=Web3.to_checksum_address(CONTRACT_ADDRESS),
        abi=_load_abi(),
    )


def _verify_chain_id() -> int:
    if not w3.is_connected():
        raise RuntimeError("Blockchain RPC unavailable")

    chain_id = w3.eth.chain_id

    if chain_id != EXPECTED_CHAIN_ID:
        raise RuntimeError(
            f"Unexpected blockchain network: {chain_id}"
        )

    return chain_id


def verify_network():
    _verify_chain_id()
    contract = _get_contract()

    if not w3.eth.get_code(contract.address):
        raise RuntimeError("Contract not deployed")

    return contract


def get_network_info() -> dict:
    chain_id = _verify_chain_id()

    return {
        "network": _network_name(chain_id),
        "chain_id": chain_id,
        "contract_address": CONTRACT_ADDRESS or None,
    }


def get_owner():
    contract = verify_network()
    return contract.functions.owner().call()


def is_authorized(address: str):
    if not Web3.is_address(address):
        raise ValueError("Invalid Ethereum address")

    contract = verify_network()

    return contract.functions.isAuthorized(
        Web3.to_checksum_address(address)
    ).call()
