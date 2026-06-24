from datetime import datetime

from app.extensions import db
from app.models.investigation import Investigation, InvestigationNote
from app.models.alert import Alert
from app.services.audit_service import AuditService

# A controlled set, not free text -- this is what later lets us measure
# detection quality (true positive rate vs. false positive rate) and use
# closed cases as labeled training data for the supervised ML model.
VALID_DISPOSITIONS = {"confirmed_insider_threat", "policy_violation", "false_positive", "inconclusive"}


class InvestigationService:
    def __init__(self, session=None):
        self.session = session or db.session
        self.audit_service = AuditService(session=self.session)

    def open_case(self, employee_id, opened_by_user_id, assigned_to=None, alert_id=None):
        investigation = Investigation(
            employee_id=employee_id,
            alert_id=alert_id,
            assigned_to=assigned_to,
            status="open",
            opened_at=datetime.utcnow(),
        )
        self.session.add(investigation)
        self.session.flush()  # get investigation.id before committing

        if alert_id:
            alert = self.session.get(Alert, alert_id)
            if alert:
                alert.status = "investigating"

        self.session.commit()

        self.audit_service.log_action(
            action="investigation_opened",
            user_id=opened_by_user_id,
            entity_type="investigation",
            entity_id=investigation.id,
            details={"employee_id": employee_id, "alert_id": alert_id},
        )
        return investigation

    def add_note(self, investigation_id, author_id, content):
        note = InvestigationNote(
            investigation_id=investigation_id,
            author_id=author_id,
            content=content,
        )
        self.session.add(note)
        self.session.commit()

        self.audit_service.log_action(
            action="investigation_note_added",
            user_id=author_id,
            entity_type="investigation",
            entity_id=investigation_id,
        )
        return note

    def close_case(self, investigation_id, disposition, closed_by_user_id):
        if disposition not in VALID_DISPOSITIONS:
            raise ValueError(f"Invalid disposition '{disposition}'. Must be one of {VALID_DISPOSITIONS}")

        investigation = self.session.get(Investigation, investigation_id)
        if not investigation:
            return None

        investigation.status = "closed"
        investigation.disposition = disposition
        investigation.closed_at = datetime.utcnow()

        # Closing the case is what resolves the alert that spawned it --
        # an analyst shouldn't have to remember to flip the alert separately.
        if investigation.alert_id:
            alert = self.session.get(Alert, investigation.alert_id)
            if alert:
                alert.status = "false_positive" if disposition == "false_positive" else "resolved"

        self.session.commit()

        self.audit_service.log_action(
            action="investigation_closed",
            user_id=closed_by_user_id,
            entity_type="investigation",
            entity_id=investigation.id,
            details={"disposition": disposition},
        )
        return investigation
