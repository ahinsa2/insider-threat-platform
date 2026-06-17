"""
Run this once to bootstrap the platform: creates the four standard roles and
prompts for a first admin account. Safe to run more than once — it skips
anything that already exists rather than erroring or duplicating rows.

Usage (from the project root, venv activated):
    python scripts/seed_roles_and_admin.py
"""

import os
import sys
import getpass

# Make `app` importable when this script is run directly (not as a package).
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models.role import Role
from app.models.user import User

DEFAULT_ROLES = [
    ("admin", "Full system access: manages users, roles, and configuration"),
    ("analyst", "Tier 1 SOC analyst: views alerts, triages, escalates"),
    ("investigator", "Tier 2/3: manages investigations and evidence"),
    ("auditor", "Read-only access to audit logs and evidence integrity records"),
]


def seed_roles():
    created = []
    for name, description in DEFAULT_ROLES:
        if not Role.query.filter_by(name=name).first():
            db.session.add(Role(name=name, description=description))
            created.append(name)
    db.session.commit()
    return created


def seed_admin_user():
    if User.query.filter_by(username="admin").first():
        print("Admin user already exists — skipping.")
        return

    admin_role = Role.query.filter_by(name="admin").first()

    print("\nCreating the first admin user.")
    username = input("Admin username [admin]: ").strip() or "admin"
    email = input("Admin email: ").strip()
    password = getpass.getpass("Admin password (input hidden): ")

    user = User(username=username, email=email, role_id=admin_role.id)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    print(f"Admin user '{username}' created.")


if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        created = seed_roles()
        print(f"Created roles: {', '.join(created)}" if created else "Roles already exist — skipping.")
        seed_admin_user()