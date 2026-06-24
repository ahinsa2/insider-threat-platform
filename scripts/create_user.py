"""
Creates a single user with a chosen role -- mainly so you can create one
analyst, one investigator, and one auditor account, log in as each, and
verify @require_role actually denies what it should, not just allows what
it should. Run once per account you want.

Usage (project root, venv activated):
    python scripts/create_user.py
"""

import os
import sys
import getpass

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models.role import Role
from app.models.user import User

if __name__ == "__main__":
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        roles = Role.query.all()
        print("Available roles:", ", ".join(r.name for r in roles))

        username = input("Username: ").strip()
        if User.query.filter_by(username=username).first():
            print(f"User '{username}' already exists.")
            sys.exit(1)

        email = input("Email: ").strip()
        role_name = input("Role: ").strip()
        role = Role.query.filter_by(name=role_name).first()
        if not role:
            print(f"No such role '{role_name}'.")
            sys.exit(1)

        password = getpass.getpass("Password (hidden): ")

        user = User(username=username, email=email, role_id=role.id)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print(f"Created user '{username}' with role '{role_name}'.")
