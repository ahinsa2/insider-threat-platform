from datetime import datetime, timedelta

from app.extensions import db
from app.models.activity import Activity
from app.models.risk_score import RiskScore
from app.ml.feature_engineering import extract_features


class RiskScoringService:
    """
    Rule-based score is always computed. The ML anomaly score is blended in
    only when a trained model actually exists -- ML should make scoring
    better when available, never be a single point of failure for the whole
    risk engine. Feature extraction itself now lives in app/ml/feature_engineering.py,
    shared with the ML model, so both scoring approaches are looking at
    exactly the same underlying evidence.
    """

    def __init__(self, session=None, window_days=30):
        self.session = session or db.session
        self.window_days = window_days

    def _get_recent_activities(self, employee_id):
        cutoff = datetime.utcnow() - timedelta(days=self.window_days)
        return (
            self.session.query(Activity)
            .filter(Activity.employee_id == employee_id, Activity.occurred_at >= cutoff)
            .all()
        )

    def _score_from_features(self, features):
        after_hours_score = min(features["after_hours_count"] * 15, 40)
        usb_score = min(features["usb_count"] * 20 + features["usb_volume_total"] / 100, 40)
        sensitive_score = min(features["sensitive_access_count"] * 10, 20)

        total = round(min(after_hours_score + usb_score + sensitive_score, 100), 2)

        breakdown = {
            "after_hours_score": round(after_hours_score, 2),
            "usb_score": round(usb_score, 2),
            "sensitive_access_score": round(sensitive_score, 2),
            "raw_features": features,
        }
        return total, breakdown

    @staticmethod
    def _tier_for_score(score):
        if score <= 25:
            return "low"
        if score <= 50:
            return "medium"
        if score <= 75:
            return "high"
        return "critical"

    def _get_ml_anomaly_score(self, employee_id, features):
        """
        Returns None if no trained model exists, or if anything at all goes
        wrong loading/running it. A missing or broken ML model must never
        take down risk scoring -- it just means scoring falls back to rules
        alone, exactly as it always did before this phase existed.
        """
        try:
            from app.services.ml_service import MLPredictionService
            ml_service = MLPredictionService(session=self.session)
            return ml_service.predict(employee_id, features=features)
        except Exception:
            return None

    def calculate_score(self, employee_id):
        activities = self._get_recent_activities(employee_id)
        features = extract_features(activities)
        rule_score, breakdown = self._score_from_features(features)

        ml_score = self._get_ml_anomaly_score(employee_id, features)

        if ml_score is not None:
            final_score = round(min(rule_score * 0.6 + ml_score * 0.4, 100), 2)
            breakdown["ml_anomaly_score"] = round(ml_score, 2)
            breakdown["blend"] = "60% rule-based + 40% ML anomaly"
        else:
            final_score = rule_score
            breakdown["ml_anomaly_score"] = None
            breakdown["blend"] = "rule-based only (no trained ML model yet)"

        tier = self._tier_for_score(final_score)

        risk_score = RiskScore(
            employee_id=employee_id,
            score=final_score,
            risk_tier=tier,
            rule_component=rule_score,
            ml_component=ml_score,
            factor_breakdown=breakdown,
            calculated_at=datetime.utcnow(),
        )
        self.session.add(risk_score)
        self.session.commit()
        return risk_score

    def recalculate_all(self):
        from app.models.employee import Employee
        return [self.calculate_score(emp.id) for emp in self.session.query(Employee).all()]
