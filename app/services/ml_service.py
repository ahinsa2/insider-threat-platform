import os
from datetime import datetime, timedelta

import joblib

from app.extensions import db
from app.models.activity import Activity
from app.models.employee import Employee
from app.models.ml_model import MLModel
from app.models.ml_prediction import MLPrediction
from app.ml.feature_engineering import extract_features, feature_dict_to_vector, FEATURE_KEYS
from app.ml.train import train_isolation_forest
from app.ml.predict import score_to_0_100

ARTIFACT_DIR = os.path.join("app", "ml", "artifacts")
WINDOW_DAYS = 30
MODEL_NAME = "isolation_forest_anomaly"


class MLPredictionService:
    """
    Owns everything DB- and filesystem-related for the ML layer: pulling
    training data, saving/loading the joblib artifact, and recording
    predictions. app/ml/train.py and app/ml/predict.py stay pure
    scikit-learn logic with zero knowledge of Flask, SQLAlchemy, or models --
    this service is the only thing that bridges the two worlds.
    """

    def __init__(self, session=None):
        self.session = session or db.session
        os.makedirs(ARTIFACT_DIR, exist_ok=True)

    def _get_recent_activities(self, employee_id):
        cutoff = datetime.utcnow() - timedelta(days=WINDOW_DAYS)
        return (
            self.session.query(Activity)
            .filter(Activity.employee_id == employee_id, Activity.occurred_at >= cutoff)
            .all()
        )

    def _build_training_matrix(self):
        employees = self.session.query(Employee).all()
        rows = [feature_dict_to_vector(extract_features(self._get_recent_activities(e.id))) for e in employees]
        return rows, [e.id for e in employees]

    def train_model(self):
        feature_vectors, employee_ids = self._build_training_matrix()

        if len(feature_vectors) < 2:
            raise ValueError("Need at least 2 employees with activity to train a model.")

        model, raw_scores = train_isolation_forest(feature_vectors)

        # Deactivate any previously active model of this name before
        # registering the new one -- exactly one model should be "active"
        # (the one actually serving predictions) at any given time.
        for old_model in self.session.query(MLModel).filter_by(name=MODEL_NAME, is_active=True).all():
            old_model.is_active = False

        next_version = self.session.query(MLModel).filter_by(name=MODEL_NAME).count() + 1
        file_path = os.path.join(ARTIFACT_DIR, f"isolation_forest_v{next_version}.joblib")
        joblib.dump(model, file_path)

        ml_model = MLModel(
            name=MODEL_NAME,
            version=next_version,
            algorithm="IsolationForest",
            file_path=file_path,
            metrics={
                "num_employees_trained_on": len(feature_vectors),
                "raw_score_min": min(raw_scores),
                "raw_score_max": max(raw_scores),
                "feature_keys": FEATURE_KEYS,
            },
            is_active=True,
        )
        self.session.add(ml_model)
        self.session.commit()
        return ml_model

    def _get_active_model_row(self):
        return (
            self.session.query(MLModel)
            .filter_by(name=MODEL_NAME, is_active=True)
            .order_by(MLModel.trained_at.desc())
            .first()
        )

    def predict(self, employee_id, features=None):
        """Returns None if no trained model exists -- callers must treat
        that as "fall back to rules only", not as an error."""
        model_row = self._get_active_model_row()
        if not model_row:
            return None

        model = joblib.load(model_row.file_path)

        if features is None:
            features = extract_features(self._get_recent_activities(employee_id))

        vector = feature_dict_to_vector(features)
        raw_score = -model.decision_function([vector])[0]

        metrics = model_row.metrics or {}
        anomaly_score = score_to_0_100(
            raw_score,
            metrics.get("raw_score_min", raw_score),
            metrics.get("raw_score_max", raw_score),
        )

        prediction = MLPrediction(
            employee_id=employee_id,
            model_id=model_row.id,
            anomaly_score=anomaly_score,
        )
        self.session.add(prediction)
        self.session.commit()

        return anomaly_score