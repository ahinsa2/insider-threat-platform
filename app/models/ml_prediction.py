from datetime import datetime

from app.extensions import db


class MLPrediction(db.Model):
    """
    One row per inference call -- append-only like RiskScore, for the same
    reason: being able to see how a specific employee's anomaly score
    trended over time, and which exact model version produced each one.
    """

    __tablename__ = "ml_predictions"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    model_id = db.Column(db.Integer, db.ForeignKey("ml_models.id"), nullable=False)
    anomaly_score = db.Column(db.Float, nullable=False)
    predicted_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship("Employee", backref="ml_predictions")
    model = db.relationship("MLModel", backref="predictions")

    def __repr__(self):
        return f"<MLPrediction emp={self.employee_id} score={self.anomaly_score}>"