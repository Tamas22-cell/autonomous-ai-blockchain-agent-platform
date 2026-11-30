import os
from dotenv import load_dotenv
from web3 import Web3

load_dotenv()

RPC_URL = os.getenv(
    "ETH_RPC_URL",
    "https://ethereum-sepolia-rpc.publicnode.com"
)

w3 = Web3(Web3.HTTPProvider(
    RPC_URL,
    request_kwargs={"timeout": 15}
))

def network_status():
    if not w3.is_connected():
        raise ConnectionError("Blockchain RPC unavailable")

    chain_id = w3.eth.chain_id

    if chain_id != 11155111:
        raise RuntimeError("Unexpected blockchain network")

    return {
        "network": "Ethereum Sepolia",
        "connected": True,
        "chain_id": chain_id,
        "block_number": w3.eth.block_number,
        "gas_price_gwei": float(
            w3.from_wei(w3.eth.gas_price, "gwei")
        )
    }
