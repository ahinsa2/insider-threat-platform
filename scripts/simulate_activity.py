"""
Generates synthetic employee activity for testing the risk scoring engine.

Creates a handful of sample employees if none exist, then generates ~30 days
of activity per employee -- mostly normal business-hours behavior, but one
employee deliberately gets a recurring suspicious pattern (after-hours file
access to sensitive resources + USB usage with large data volumes) so the
scoring/alerting logic we build next has something real to catch. Without at
least one genuinely anomalous employee in the data, there'd be no way to
prove the detection logic actually works when you demo this project.

Usage (project root, venv activated):
    python scripts/simulate_activity.py
"""

import os
import sys
import random
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models.employee import Employee
from app.services.activity_service import ActivityIngestionService

SAMPLE_EMPLOYEES = [
    ("EMP001", "Asha Rao", "Finance", "Financial Analyst"),
    ("EMP002", "Daniel Kim", "Engineering", "Backend Engineer"),
    ("EMP003", "Priya Singh", "HR", "HR Generalist"),
    ("EMP004", "Marcus Webb", "Engineering", "Senior DevOps Engineer"),  # planted suspicious pattern
    ("EMP005", "Lena Ortiz", "Sales", "Account Executive"),
]

SUSPICIOUS_EMPLOYEE_CODES = {"EMP004"}

ACTIVITY_TYPES_NORMAL = ["login", "file_access", "email"]
SENSITIVE_RESOURCES = ["payroll_db", "customer_pii_export", "source_code_repo", "finance_reports"]
NORMAL_RESOURCES = ["shared_drive", "company_wiki", "calendar", "internal_chat"]


def ensure_employees():
    created = []
    for code, name, dept, title in SAMPLE_EMPLOYEES:
        if not Employee.query.filter_by(employee_code=code).first():
            db.session.add(
                Employee(employee_code=code, full_name=name, department=dept, job_title=title)
            )
            created.append(code)
    db.session.commit()
    return created


def random_internal_ip():
    return f"10.0.0.{random.randint(2, 250)}"


def generate_normal_day(employee_id, day, ingestion):
    """A handful of ordinary business-hours events."""
    for _ in range(random.randint(3, 8)):
        occurred_at = day.replace(hour=random.randint(9, 17), minute=random.randint(0, 59))
        ingestion.ingest_event(
            employee_id=employee_id,
            activity_type=random.choice(ACTIVITY_TYPES_NORMAL),
            resource=random.choice(NORMAL_RESOURCES),
            source_ip=random_internal_ip(),
            occurred_at=occurred_at,
        )


def generate_suspicious_day(employee_id, day, ingestion):
    """Normal activity plus a planted after-hours + USB exfiltration pattern."""
    generate_normal_day(employee_id, day, ingestion)

    late_hour = random.choice([23, 0, 1, 2])
    after_hours_time = day.replace(hour=late_hour, minute=random.randint(0, 59))

    ingestion.ingest_event(
        employee_id=employee_id,
        activity_type="file_access",
        resource=random.choice(SENSITIVE_RESOURCES),
        source_ip=random_internal_ip(),
        occurred_at=after_hours_time,
        raw_metadata={"after_hours": True},
    )

    ingestion.ingest_event(
        employee_id=employee_id,
        activity_type="usb",
        resource="USB_DEVICE_4521",
        occurred_at=after_hours_time + timedelta(minutes=random.randint(5, 30)),
        raw_metadata={"data_volume_mb": random.randint(500, 4000)},
    )


def run_simulation(days_back=30):
    ingestion = ActivityIngestionService()
    employees = Employee.query.all()
    today = datetime.utcnow()

    for day_offset in range(days_back, 0, -1):
        day = today - timedelta(days=day_offset)
        for emp in employees:
            if emp.employee_code in SUSPICIOUS_EMPLOYEE_CODES and random.random() < 0.4:
                generate_suspicious_day(emp.id, day, ingestion)
            else:
                generate_normal_day(emp.id, day, ingestion)


if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        created = ensure_employees()
        print(f"Created employees: {', '.join(created)}" if created else "Sample employees already exist.")
        print("Generating ~30 days of synthetic activity...")
        run_simulation(days_back=30)
        print("Done.")
