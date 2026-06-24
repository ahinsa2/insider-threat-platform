from datetime import datetime

from app.extensions import db


class AlertRule(db.Model):
    """
    Rules live as data, not as hardcoded if/else branches in code. A real
    security team tunes detection thresholds constantly as they learn what's
    noisy vs. meaningful -- storing condition_definition as JSON means an
    admin could adjust sensitivity without a redeploy (the actual admin UI
    for that is a later phase; the data model needs to support it now).
    """

    __tablename__ = "alert_rules"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)
    condition_definition = db.Column(db.JSON, nullable=False)  # e.g. {"min_tier": "critical"}
    severity = db.Column(db.String(20), nullable=False)  # low / medium / high / critical
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<AlertRule {self.name} severity={self.severity}>"
