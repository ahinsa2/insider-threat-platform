from datetime import datetime

from app.extensions import db


class Employee(db.Model):
    """
    Represents the monitored population — separate from User on purpose.
    A real company's employee directory (HR data) is a different system of
    record from "who has a login to the security platform," and conflating
    the two would make it impossible to monitor employees who never log
    into this tool themselves (which is most of them).
    """

    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(20), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    department = db.Column(db.String(80), nullable=True)
    job_title = db.Column(db.String(80), nullable=True)
    hire_date = db.Column(db.Date, nullable=True)
    termination_date = db.Column(db.Date, nullable=True)
    is_flagged_hr_risk = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Employee {self.employee_code} - {self.full_name}>"