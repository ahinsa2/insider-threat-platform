from datetime import datetime

from app.extensions import db


class EvidenceBlockchainRecord(db.Model):
    """
    A local cache/index of what's on-chain, for fast lookup -- this table is
    NOT the source of truth. The blockchain itself is. If this row and the
    chain ever disagree, the chain wins; that's the entire point of having
    a blockchain layer in the first place.
    """

    __tablename__ = "evidence_blockchain_records"

    id = db.Column(db.Integer, primary_key=True)
    evidence_id = db.Column(db.Integer, db.ForeignKey("evidence.id"), nullable=False, unique=True)
    tx_hash = db.Column(db.String(66), nullable=False)
    block_number = db.Column(db.Integer, nullable=False)
    contract_address = db.Column(db.String(42), nullable=False)
    recorded_hash = db.Column(db.String(64), nullable=False)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)

    evidence = db.relationship("Evidence", backref=db.backref("blockchain_record", uselist=False))

    def __repr__(self):
        return f"<EvidenceBlockchainRecord evidence_id={self.evidence_id} tx={self.tx_hash}>"
