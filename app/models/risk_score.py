from datetime import datetime

from app.extensions import db


class RiskScore(db.Model):
    """
    Append-only: every recalculation inserts a new row rather than updating
    an existing one. This is a deliberate simplification of the architecture
    doc's separate risk_scores / risk_score_history tables -- one table, used
    append-only, gives the same trend-over-time capability with less schema
    to maintain. "Current score" for an employee is just the most recent row,
    ordered by calculated_at.
    """

    __tablename__ = "risk_scores"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    score = db.Column(db.Float, nullable=False)
    risk_tier = db.Column(db.String(20), nullable=False)  # low / medium / high / critical
    rule_component = db.Column(db.Float, nullable=True)
    ml_component = db.Column(db.Float, nullable=True)  # stays None until Phase 4 (ML) lands
    factor_breakdown = db.Column(db.JSON, nullable=True)
    calculated_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship("Employee", backref="risk_scores")

    def __repr__(self):
        return f"<RiskScore emp={self.employee_id} score={self.score} tier={self.risk_tier}>"
