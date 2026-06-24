from datetime import datetime

from app.extensions import db


class Evidence(db.Model):
    """
    Deliberately blockchain-agnostic. This table only knows about the file
    and its hash; a separate blockchain-record table gets added in the next
    phase rather than bolting blockchain fields onto this model directly --
    that keeps EvidenceService usable and testable on its own before
    BlockchainService exists at all.
    """

    __tablename__ = "evidence"

    id = db.Column(db.Integer, primary_key=True)
    investigation_id = db.Column(db.Integer, db.ForeignKey("investigations.id"), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    sha256_hash = db.Column(db.String(64), nullable=False)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    investigation = db.relationship("Investigation", backref="evidence_items")
    uploader = db.relationship("User")

    def __repr__(self):
        return f"<Evidence #{self.id} inv={self.investigation_id} file={self.file_name}>"
