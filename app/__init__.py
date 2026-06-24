import os

from flask import Flask

from app.config import config_by_name
from app.extensions import db, migrate, jwt


def create_app(config_name=None):
    """
    Application factory. Returns a fully configured Flask app.
    """
    config_name = config_name or os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    from app.models import (  # noqa: F401
        role, user, employee, audit_log, activity, risk_score,
        alert_rule, alert, investigation, evidence, evidence_blockchain_record,
        ml_model, ml_prediction,
    )

    register_blueprints(app)

    return app


def register_blueprints(app):
    from app.api.auth_routes import auth_bp
    from app.api.alert_routes import alert_bp
    from app.api.investigation_routes import investigation_bp
    from app.api.audit_routes import audit_bp
    from app.api.employee_routes import employee_bp
    from app.views import view_bp

    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(alert_bp, url_prefix="/api/v1/alerts")
    app.register_blueprint(investigation_bp, url_prefix="/api/v1/investigations")
    app.register_blueprint(audit_bp, url_prefix="/api/v1/audit-logs")
    app.register_blueprint(employee_bp, url_prefix="/api/v1/employees")
    app.register_blueprint(view_bp)
