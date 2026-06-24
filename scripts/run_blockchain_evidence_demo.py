"""
Full blockchain evidence integrity demo:

1. Attaches a fresh evidence file and seals its hash on the local Ganache
   blockchain via the EvidenceRegistry smart contract.
2. Verifies it -- both the DB-level check and the blockchain-level check
   should report "intact".
3. Simulates a SOPHISTICATED attacker: someone who can edit both the
   evidence file on disk *and* the evidence.sha256_hash row in the
   database, so the simple DB-level check is fooled into still saying
   "intact" even though the real file changed.
4. Re-verifies -- the DB-level check incorrectly says "intact" (fooled),
   but the blockchain-level check correctly says "TAMPERED", because the
   attacker has no way to alter what's already been written to the chain.

This is the actual point of the blockchain layer: it stays correct even
when the database itself has been compromised.

Requires CONTRACT_ADDRESS to be set in .env (run scripts/deploy_contract.py
first if you haven't deployed yet, and make sure Ganache is still running).

Usage (project root, venv activated):
    python scripts/run_blockchain_evidence_demo.py
"""

import hashlib
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.role import Role
from app.models.user import User
from app.services.evidence_service import EvidenceService

SAMPLE_CONTENT = """Investigation Closing Summary
Case: Marcus Webb (EMP004)
Disposition: confirmed_insider_threat

This document is the official sealed record of the evidence reviewed during
this investigation, hashed and anchored to the blockchain at the time of
collection.
"""


def sha256_of(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        admin = User.query.join(Role).filter(Role.name == "admin").first()
        investigation = Investigation.query.first()
        if not admin or not investigation:
            print("Missing admin user or investigation -- run earlier demo scripts first.")
            sys.exit(1)

        sample_path = os.path.join("instance", "sealed_evidence_export.txt")
        with open(sample_path, "w") as f:
            f.write(SAMPLE_CONTENT)

        service = EvidenceService()
        evidence = service.attach_evidence(
            investigation_id=investigation.id,
            uploaded_by=admin.id,
            source_file_path=sample_path,
            original_filename="closing_summary_EMP004.txt",
        )
        print(f"Attached evidence #{evidence.id}, sha256={evidence.sha256_hash}")

        print("Sealing hash on the blockchain ...")
        chain_record = service.seal_on_chain(evidence.id)
        print(f"Sealed: tx={chain_record.tx_hash}, block={chain_record.block_number}")

        result = service.verify_evidence_full(evidence.id)
        print("\nBefore tampering:")
        print(f"  DB-level check:    {result['db_check']}")
        print(f"  Blockchain check:  {result['chain_check']}")

        # Simulate a sophisticated attacker who edits BOTH the file on disk
        # AND the database row, so the file and the DB hash agree with each
        # other -- but neither matches what was sealed on-chain.
        tampered_text = "TAMPERED CONTENT: this evidence has been altered after collection."
        with open(evidence.file_path, "w") as f:
            f.write(tampered_text)

        evidence_row = db.session.get(Evidence, evidence.id)
        evidence_row.sha256_hash = sha256_of(tampered_text)
        db.session.commit()

        result_after = service.verify_evidence_full(evidence.id)
        print("\nAfter a sophisticated attacker edits BOTH the file and the database row:")
        print(f"  DB-level check:    {result_after['db_check']}   <-- fooled: file now matches the forged DB hash")
        print(f"  Blockchain check:  {result_after['chain_check']}   <-- still catches it")
        print(f"\n  DB recorded hash:   {result_after['db_recorded_hash']}")
        print(f"  Blockchain hash:    {result_after['chain_recorded_hash']}")
        print(f"  Current file hash:  {result_after['current_file_hash']}")
