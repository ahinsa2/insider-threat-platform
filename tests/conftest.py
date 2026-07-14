"""
Shared fixtures for all test modules.

Tests run against an in-memory SQLite database (TestingConfig) so they
never touch the real development database -- isolated, fast, and safe to
run in any order without cleanup steps between them.
"""

import pytest

from app import create_app
from app.extensions import db as _db
from app.models.role import Role
from app.models.user import User
from app.models.employee import Employee


@pytest.fixture(scope="session")
def app():
    """One app instance per test session, configured for testing."""
    application = create_app("testing")
    with application.app_context():
        _db.create_all()
        _seed_roles()
        yield application
        _db.drop_all()


@pytest.fixture(scope="session")
def db(app):
    return _db


@pytest.fixture(scope="session")
def admin_user(app, db):
    role = Role.query.filter_by(name="admin").first()
    user = User(username="test_admin", email="admin@test.com", role_id=role.id)
    user.set_password("testpass123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture(scope="session")
def analyst_user(app, db):
    role = Role.query.filter_by(name="analyst").first()
    user = User(username="test_analyst", email="analyst@test.com", role_id=role.id)
    user.set_password("testpass123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture(scope="session")
def auditor_user(app, db):
    role = Role.query.filter_by(name="auditor").first()
    user = User(username="test_auditor", email="auditor@test.com", role_id=role.id)
    user.set_password("testpass123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture(scope="session")
def sample_employee(app, db):
    emp = Employee(
        employee_code="TEST001",
        full_name="Test Employee",
        department="Engineering",
        job_title="Engineer",
    )
    db.session.add(emp)
    db.session.commit()
    return emp


@pytest.fixture()
def client(app):
    return app.test_client()


def _seed_roles():
    for name, desc in [
        ("admin", "Full system access"),
        ("analyst", "Tier 1 SOC analyst"),
        ("investigator", "Tier 2/3 investigator"),
        ("auditor", "Read-only auditor"),
    ]:
        if not Role.query.filter_by(name=name).first():
            _db.session.add(Role(name=name, description=desc))
    _db.session.commit()
