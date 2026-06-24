import hashlib
import os
import shutil
import uuid
from datetime import datetime

from app.extensions import db
from app.models.evidence import Evidence
from app.services.audit_service import AuditService

EVIDENCE_STORAGE_DIR = os.path.join("instance", "evidence_files")


class EvidenceService:
    """
    attach_evidence() handles the DB-only half: file storage + SHA-256 hash.
    seal_on_chain() and verify_evidence_full() are the blockchain half, added
    on top without changing attach_evidence at all -- proof that the two
    halves really were independent, as planned from the start.
    """

    def __init__(self, session=None, storage_dir=EVIDENCE_STORAGE_DIR):
        self.session = session or db.session
        self.storage_dir = storage_dir
        self.audit_service = AuditService(session=self.session)
        os.makedirs(self.storage_dir, exist_ok=True)

    @staticmethod
    def _compute_sha256(file_path):
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def attach_evidence(self, investigation_id, uploaded_by, source_file_path, original_filename=None):
        original_filename = original_filename or os.path.basename(source_file_path)

        stored_filename = f"{uuid.uuid4().hex}_{original_filename}"
        stored_path = os.path.join(self.storage_dir, stored_filename)
        shutil.copy2(source_file_path, stored_path)

        file_hash = self._compute_sha256(stored_path)

        evidence = Evidence(
            investigation_id=investigation_id,
            file_name=original_filename,
            file_path=stored_path,
            sha256_hash=file_hash,
            uploaded_by=uploaded_by,
            uploaded_at=datetime.utcnow(),
        )
        self.session.add(evidence)
        self.session.commit()

        self.audit_service.log_action(
            action="evidence_attached",
            user_id=uploaded_by,
            entity_type="evidence",
            entity_id=evidence.id,
            details={
                "investigation_id": investigation_id,
                "file_name": original_filename,
                "sha256": file_hash,
            },
        )
        return evidence

    def verify_evidence(self, evidence_id):
        """DB-only check, kept from the previous phase for backward compatibility."""
        evidence = self.session.get(Evidence, evidence_id)
        if not evidence:
            return None
        if not os.path.exists(evidence.file_path):
            return {"evidence_id": evidence_id, "status": "missing"}

        current_hash = self._compute_sha256(evidence.file_path)
        status = "intact" if current_hash == evidence.sha256_hash else "TAMPERED"
        return {
            "evidence_id": evidence_id,
            "status": status,
            "recorded_hash": evidence.sha256_hash,
            "current_hash": current_hash,
        }

    def seal_on_chain(self, evidence_id):
        """
        Records this evidence's hash on the EvidenceRegistry smart contract.
        Called as an explicit second step, deliberately separate from
        attach_evidence -- if sealing fails (Ganache down, contract not
        deployed yet), the evidence is still safely attached in the DB;
        sealing can always be retried without re-uploading anything.
        """
        from app.models.evidence_blockchain_record import EvidenceBlockchainRecord
        from app.services.blockchain_service import BlockchainService

        evidence = self.session.get(Evidence, evidence_id)
        if not evidence:
            return None

        blockchain_service = BlockchainService()
        result = blockchain_service.record_hash(
            evidence_id=evidence.id,
            file_hash_hex=evidence.sha256_hash,
            case_id=evidence.investigation_id,
        )

        record = EvidenceBlockchainRecord(
            evidence_id=evidence.id,
            tx_hash=result["tx_hash"],
            block_number=result["block_number"],
            contract_address=blockchain_service.contract.address,
            recorded_hash=evidence.sha256_hash,
        )
        self.session.add(record)
        self.session.commit()

        self.audit_service.log_action(
            action="evidence_sealed_on_chain",
            entity_type="evidence",
            entity_id=evidence.id,
            details={"tx_hash": result["tx_hash"], "block_number": result["block_number"]},
        )
        return record

    def verify_evidence_full(self, evidence_id):
        """
        Two independent checks against the same current file hash:
          - db_check:    current file hash vs. evidence.sha256_hash (DB row)
          - chain_check: current file hash vs. the hash actually recorded
                         on-chain, fetched fresh from the contract every time

        The DB check can be fooled by anyone who can edit both the file and
        the database row together. The chain check cannot -- there is no
        application code path that lets this service, or any admin, alter
        what's already been written to the contract.
        """
        from app.models.evidence_blockchain_record import EvidenceBlockchainRecord
        from app.services.blockchain_service import BlockchainService

        evidence = self.session.get(Evidence, evidence_id)
        if not evidence:
            return None
        if not os.path.exists(evidence.file_path):
            return {"evidence_id": evidence_id, "db_check": "missing", "chain_check": "missing"}

        current_file_hash = self._compute_sha256(evidence.file_path)
        db_check = "intact" if current_file_hash == evidence.sha256_hash else "TAMPERED"

        chain_record = (
            self.session.query(EvidenceBlockchainRecord)
            .filter_by(evidence_id=evidence_id)
            .first()
        )

        chain_check = "not_sealed"
        chain_hash = None
        if chain_record:
            blockchain_service = BlockchainService()
            on_chain = blockchain_service.get_record(evidence_id)
            chain_hash = on_chain["file_hash_hex"]
            chain_check = "intact" if current_file_hash == chain_hash else "TAMPERED"

        return {
            "evidence_id": evidence_id,
            "db_recorded_hash": evidence.sha256_hash,
            "current_file_hash": current_file_hash,
            "db_check": db_check,
            "chain_recorded_hash": chain_hash,
            "chain_check": chain_check,
        }
