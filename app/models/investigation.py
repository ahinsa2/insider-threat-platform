from datetime import datetime

from app.extensions import db


class Investigation(db.Model):
    """
    alert_id is nullable on purpose -- an investigator can open a case
    proactively from a risk profile they're concerned about, not only by
    escalating an existing alert. When it does come from an alert, closing
    the case automatically resolves that alert (see InvestigationService).
    """

    __tablename__ = "investigations"

    id = db.Column(db.Integer, primary_key=True)
    alert_id = db.Column(db.Integer, db.ForeignKey("alerts.id"), nullable=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    status = db.Column(db.String(20), default="open")  # open / in_progress / closed
    disposition = db.Column(db.String(50), nullable=True)
    opened_at = db.Column(db.DateTime, default=datetime.utcnow)
    closed_at = db.Column(db.DateTime, nullable=True)

    employee = db.relationship("Employee", backref="investigations")
    alert = db.relationship("Alert", backref="investigations")
    assignee = db.relationship("User", backref="assigned_investigations")

    def __repr__(self):
        return f"<Investigation #{self.id} emp={self.employee_id} status={self.status}>"


class InvestigationNote(db.Model):
    """
    Free-text timeline entries -- deliberately separate from `disposition`
    on the Investigation itself. Notes are the analyst's narrative; the
    disposition is the structured outcome used for metrics and, later,
    as a training label for the supervised ML model.
    """

    __tablename__ = "investigation_notes"

    id = db.Column(db.Integer, primary_key=True)
    investigation_id = db.Column(db.Integer, db.ForeignKey("investigations.id"), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    investigation = db.relationship("Investigation", backref="notes")
    author = db.relationship("User")

    def __repr__(self):
        return f"<InvestigationNote inv={self.investigation_id} by={self.author_id}>"
