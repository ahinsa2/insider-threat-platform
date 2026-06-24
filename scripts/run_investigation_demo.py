"""
Demonstrates the full alert-to-resolution loop on whatever alert currently
exists for Marcus Webb: opens an investigation from it, adds an analyst
note, closes the case as a confirmed insider threat, and shows the linked
alert automatically flip to "resolved" as a result.

Usage (project root, venv activated):
    python scripts/run_investigation_demo.py
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models.alert import Alert
from app.models.role import Role
from app.models.user import User
from app.services.investigation_service import InvestigationService

if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        # Find any user with the admin role, rather than assuming a specific
        # username -- the username someone picks during seeding shouldn't be
        # load-bearing logic anywhere else in the codebase.
        admin = User.query.join(Role).filter(Role.name == "admin").first()
        if not admin:
            print("No user with the admin role found -- run scripts/seed_roles_and_admin.py first.")
            sys.exit(1)

        alert = (
            Alert.query.filter_by(status="new").first()
            or Alert.query.order_by(Alert.id.desc()).first()
        )
        if not alert:
            print("No alert found -- run scripts/run_alert_engine.py first.")
            sys.exit(1)

        service = InvestigationService()

        investigation = service.open_case(
            employee_id=alert.employee_id,
            opened_by_user_id=admin.id,
            assigned_to=admin.id,
            alert_id=alert.id,
        )
        print(f"Opened investigation #{investigation.id} (employee_id={alert.employee_id}), "
              f"status={investigation.status}")

        note = service.add_note(
            investigation.id,
            admin.id,
            "Reviewed activity log: repeated after-hours access to source_code_repo "
            "and payroll_db, combined with USB usage and large data volumes on the "
            "same nights. Pattern is consistent with planned data exfiltration.",
        )
        print(f"Added note #{note.id}")

        closed = service.close_case(investigation.id, "confirmed_insider_threat", admin.id)
        print(f"Closed investigation #{closed.id}: disposition={closed.disposition}, status={closed.status}")

        refreshed_alert = db.session.get(Alert, alert.id)
        print(f"Linked alert #{refreshed_alert.id} status is now: {refreshed_alert.status}")