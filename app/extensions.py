"""
Extensions are instantiated here, unbound, and initialized inside create_app().
This avoids circular imports: models import `db` from this file, not from app/__init__.py.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()