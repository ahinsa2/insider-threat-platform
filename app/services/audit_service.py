from app.extensions import db
from app.models.audit_log import AuditLog


class AuditService:
    """
    Every other service that mutates data (or, as here, makes a security-
    relevant decision like accepting/rejecting a login) calls this directly,
    rather than the route layer logging on its behalf. That guarantees the
    audit trail can't be silently skipped just because some future caller
    enters through a different route, a background job, or a script.
    """

    def __init__(self, session=None):
        self.session = session or db.session

    def log_action(self, action, user_id=None, entity_type=None, entity_id=None,
                    details=None, ip_address=None):
        entry = AuditLog(
            action=action,
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=ip_address,
        )
        self.session.add(entry)
        self.session.commit()
        return entry
