from datetime import datetime

from app.extensions import db


class MLModel(db.Model):
    """
    Metadata about a trained model artifact -- the .joblib file itself lives
    on disk (file_path); this row just tracks which model is currently
    active and what its training-time metrics looked like. is_active lets
    multiple model versions coexist in history without ambiguity about
    which one is actually serving predictions right now.
    """

    __tablename__ = "ml_models"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    version = db.Column(db.Integer, nullable=False)
    algorithm = db.Column(db.String(50), nullable=False)
    trained_at = db.Column(db.DateTime, default=datetime.utcnow)
    file_path = db.Column(db.String(500), nullable=False)
    metrics = db.Column(db.JSON, nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f"<MLModel {self.name} v{self.version} active={self.is_active}>"
