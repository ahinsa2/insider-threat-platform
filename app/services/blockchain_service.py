from app.blockchain.web3_client import get_web3, get_contract


class BlockchainService:
    """
    Everything outside app/blockchain/ talks to this class, never to Web3
    objects, ABIs, or raw transactions directly -- same layering principle
    as every other service in this codebase.
    """

    def __init__(self):
        self.w3 = get_web3()
        self.contract = get_contract(self.w3)
        # Ganache's first unlocked test account stands in for a dedicated
        # service account here. In a real deployment this would be a
        # service identity with its private key held in a secrets manager --
        # not a Ganache dev account with no real security behind it at all.
        self.account = self.w3.eth.accounts[0]

    @staticmethod
    def _hash_hex_to_bytes32(hash_hex):
        return bytes.fromhex(hash_hex)

    @staticmethod
    def _bytes32_to_hash_hex(value):
        return value.hex()

    def record_hash(self, evidence_id, file_hash_hex, case_id):
        file_hash_bytes = self._hash_hex_to_bytes32(file_hash_hex)
        tx_hash = self.contract.functions.recordEvidence(
            evidence_id, file_hash_bytes, case_id
        ).transact({"from": self.account})
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return {"tx_hash": tx_hash.hex(), "block_number": receipt.blockNumber}

    def get_record(self, evidence_id):
        file_hash_bytes, case_id, recorded_by, timestamp, exists = (
            self.contract.functions.getRecord(evidence_id).call()
        )
        return {
            "file_hash_hex": self._bytes32_to_hash_hex(file_hash_bytes),
            "case_id": case_id,
            "recorded_by": recorded_by,
            "timestamp": timestamp,
            "exists": exists,
        }
