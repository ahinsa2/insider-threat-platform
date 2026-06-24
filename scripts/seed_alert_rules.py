"""
Seeds the two default alert rules. Safe to run more than once -- skips
anything that already exists.

Usage (project root, venv activated):
    python scripts/seed_alert_rules.py
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models.alert_rule import AlertRule

DEFAULT_RULES = [
    ("critical_risk_threshold", "Employee risk score reaches the Critical tier",
     {"min_tier": "critical"}, "critical"),
    ("high_risk_threshold", "Employee risk score reaches the High tier",
     {"min_tier": "high"}, "high"),
]


def seed_alert_rules():
    created = []
    for name, description, condition, severity in DEFAULT_RULES:
        if not AlertRule.query.filter_by(name=name).first():
            db.session.add(AlertRule(
                name=name, description=description,
                condition_definition=condition, severity=severity,
            ))
            created.append(name)
    db.session.commit()
    return created


if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        created = seed_alert_rules()
        print(f"Created rules: {', '.join(created)}" if created else "Alert rules already exist -- skipping.")
