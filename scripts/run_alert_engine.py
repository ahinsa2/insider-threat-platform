"""
Evaluates every employee's latest risk score against the active alert rules
and prints whatever alerts get created. Run this after calculate_risk_scores.py
so there's something for the rules to actually evaluate against.

Usage (project root, venv activated):
    python scripts/run_alert_engine.py
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.services.alert_service import AlertService

if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        service = AlertService()
        created = service.evaluate_all()

        if not created:
            print("No new alerts created (either no rules matched, or open alerts already exist).")
        else:
            for alert in created:
                emp = alert.employee
                rule = alert.alert_rule
                print(f"ALERT #{alert.id}: {emp.employee_code} ({emp.full_name}) "
                      f"-- rule='{rule.name}' severity={alert.severity} status={alert.status}")
