from datetime import datetime

from app.extensions import db


class Alert(db.Model):
    """
    Links back to the specific RiskScore row that triggered it -- that's
    the difference between "this employee was flagged" and "this employee
    was flagged, and here's the exact evidence and breakdown from that
    moment," which is what an analyst actually needs during triage.
    """

    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    alert_rule_id = db.Column(db.Integer, db.ForeignKey("alert_rules.id"), nullable=False)
    risk_score_id = db.Column(db.Integer, db.ForeignKey("risk_scores.id"), nullable=True)
    severity = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default="new")  # new/acknowledged/investigating/resolved/false_positive
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    acknowledged_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    acknowledged_at = db.Column(db.DateTime, nullable=True)

    employee = db.relationship("Employee", backref="alerts")
    alert_rule = db.relationship("AlertRule", backref="alerts")
    risk_score = db.relationship("RiskScore", backref="alerts")

    def __repr__(self):
        return f"<Alert emp={self.employee_id} severity={self.severity} status={self.status}>"
