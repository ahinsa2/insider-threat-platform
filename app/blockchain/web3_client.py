import json
import os

from web3 import Web3

_ABI_PATH = os.path.join(os.path.dirname(__file__), "contract_abi.json")


def get_web3():
    rpc_url = os.environ.get("GANACHE_RPC_URL", "http://127.0.0.1:8545")
    return Web3(Web3.HTTPProvider(rpc_url))


def get_contract(w3=None):
    w3 = w3 or get_web3()

    contract_address = os.environ.get("CONTRACT_ADDRESS")
    if not contract_address:
        raise RuntimeError(
            "CONTRACT_ADDRESS is not set in .env -- run scripts/deploy_contract.py "
            "first, then paste the printed address into .env."
        )

    with open(_ABI_PATH) as f:
        abi = json.load(f)

    return w3.eth.contract(address=Web3.to_checksum_address(contract_address), abi=abi)
