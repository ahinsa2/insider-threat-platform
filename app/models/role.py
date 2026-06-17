from datetime import datetime

from app.extensions import db


class Role(db.Model):
    """
    Roles are stored as data (not a hardcoded enum) so an admin can see exactly
    which roles exist and what they're for without reading source code — and so
    a new role (e.g. a future 'HR liaison' role) can be added without a redeploy.
    """

    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    users = db.relationship("User", back_populates="role", lazy="dynamic")

    def __repr__(self):
        return f"<Role {self.name}>"