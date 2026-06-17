from app.extensions import db
from app.models.user import User


class AuthService:
    """
    Deliberately knows nothing about HTTP, JSON, or JWTs — it only knows how
    to check a username/password against the database. Token issuance stays
    in the route layer (it's a web concern), so this class is trivially unit
    testable without spinning up a Flask request context.
    """

    def __init__(self, session=None):
        self.session = session or db.session

    def authenticate(self, username, password):
        user = (
            self.session.query(User)
            .filter_by(username=username, is_active=True)
            .first()
        )
        if user and user.check_password(password):
            return user
        return None
