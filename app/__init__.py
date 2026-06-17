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

    from app.models import role, user, employee  # noqa: F401

    register_blueprints(app)

    return app


def register_blueprints(app):
    from app.api.auth_routes import auth_bp

    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")