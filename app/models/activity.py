from datetime import datetime

from app.extensions import db


class Activity(db.Model):
    """
    Raw activity events for monitored employees. This table grows large fast
    (a real company easily generates millions of rows here), which is exactly
    why the risk scoring engine never recomputes from full history -- it only
    ever looks at a recent rolling window of activity at scoring time.
    """

    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    activity_type = db.Column(db.String(50), nullable=False)  # login, file_access, usb, email, badge
    resource = db.Column(db.String(255), nullable=True)  # what was accessed
    source_ip = db.Column(db.String(45), nullable=True)
    occurred_at = db.Column(db.DateTime, nullable=False)
    raw_metadata = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship("Employee", backref="activities")

    def __repr__(self):
        return f"<Activity {self.activity_type} emp={self.employee_id} at {self.occurred_at}>"
