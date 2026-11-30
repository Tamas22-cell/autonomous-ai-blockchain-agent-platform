import json
from pathlib import Path
from web3 import Web3

RPC_URL = "http://127.0.0.1:8545"
CONTRACT_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3"

w3 = Web3(Web3.HTTPProvider(RPC_URL))

ROOT = Path(__file__).resolve().parents[3]

artifact = ROOT / "contracts/out/AgentAuthorization.sol/AgentAuthorization.json"

with artifact.open(encoding="utf-8") as file:
    abi = json.load(file)["abi"]

contract = w3.eth.contract(
    address=Web3.to_checksum_address(CONTRACT_ADDRESS),
    abi=abi
)

def verify_network():
    if not w3.is_connected() or w3.eth.chain_id != 31337:
        raise RuntimeError("Invalid blockchain network")

    if not w3.eth.get_code(contract.address):
        raise RuntimeError("Contract not deployed")

def get_owner():
    verify_network()
    return contract.functions.owner().call()

def is_authorized(address: str):
    verify_network()
    return contract.functions.isAuthorized(
        Web3.to_checksum_address(address)
    ).call()
