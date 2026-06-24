"""
Compiles smart_contracts/EvidenceRegistry.sol and deploys it to your local
Ganache instance. Writes the contract ABI to app/blockchain/contract_abi.json
and prints the deployed address -- paste that address into your .env file's
CONTRACT_ADDRESS line, then you're ready to seal evidence.

Requires (one-time): pip install py-solc-x
The first run downloads an actual solc compiler binary from the internet
(handled automatically by py-solc-x) -- this needs your machine's normal
internet access, separate from this project's network.

Usage (project root, venv activated, Ganache running separately):
    python scripts/deploy_contract.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from solcx import compile_source, install_solc, set_solc_version
from web3 import Web3

CONTRACT_PATH = os.path.join("smart_contracts", "EvidenceRegistry.sol")
ABI_OUTPUT_PATH = os.path.join("app", "blockchain", "contract_abi.json")
SOLC_VERSION = "0.8.19"


def compile_contract():
    install_solc(SOLC_VERSION)
    set_solc_version(SOLC_VERSION)

    with open(CONTRACT_PATH) as f:
        source = f.read()

    compiled = compile_source(source, output_values=["abi", "bin"])
    _, contract_interface = list(compiled.items())[0]
    return contract_interface["abi"], contract_interface["bin"]


def deploy_contract(abi, bytecode):
    rpc_url = os.environ.get("GANACHE_RPC_URL", "http://127.0.0.1:8545")
    w3 = Web3(Web3.HTTPProvider(rpc_url))

    if not w3.is_connected():
        raise RuntimeError(f"Could not connect to Ganache at {rpc_url} -- is it still running?")

    account = w3.eth.accounts[0]
    contract = w3.eth.contract(abi=abi, bytecode=bytecode)

    tx_hash = contract.constructor().transact({"from": account})
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return receipt.contractAddress


if __name__ == "__main__":
    print("Compiling EvidenceRegistry.sol ...")
    abi, bytecode = compile_contract()

    os.makedirs(os.path.dirname(ABI_OUTPUT_PATH), exist_ok=True)
    with open(ABI_OUTPUT_PATH, "w") as f:
        json.dump(abi, f, indent=2)
    print(f"ABI written to {ABI_OUTPUT_PATH}")

    print("Deploying to Ganache ...")
    address = deploy_contract(abi, bytecode)

    print("\nDeployed successfully.")
    print(f"Contract address: {address}")
    print("\nNow add this line to your .env file (replacing any existing CONTRACT_ADDRESS line):")
    print(f"CONTRACT_ADDRESS={address}")
