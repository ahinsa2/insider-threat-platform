from datetime import datetime

from app.extensions import db


class AuditLog(db.Model):
    """
    Append-only by design: application code only ever INSERTs rows here,
    never UPDATEs or DELETEs them. If a record here could be edited after
    the fact, it would have no value as evidence of what actually happened
    and when — the same principle that later justifies anchoring evidence
    hashes on the blockchain for anything more sensitive than a login event.
    """

    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    # Nullable because a failed login attempt, by definition, might not
    # correspond to any real user (someone guessing usernames that don't exist).
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(50), nullable=True)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.JSON, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<AuditLog {self.action} user_id={self.user_id} at {self.created_at}>"
