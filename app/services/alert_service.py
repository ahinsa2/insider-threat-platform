from datetime import datetime

from app.extensions import db
from app.models.alert import Alert
from app.models.alert_rule import AlertRule
from app.models.risk_score import RiskScore
from app.services.audit_service import AuditService

TIER_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}
OPEN_STATUSES = {"new", "acknowledged", "investigating"}


class AlertService:
    def __init__(self, session=None):
        self.session = session or db.session
        self.audit_service = AuditService(session=self.session)

    def _latest_risk_score(self, employee_id):
        return (
            self.session.query(RiskScore)
            .filter_by(employee_id=employee_id)
            .order_by(RiskScore.calculated_at.desc())
            .first()
        )

    @staticmethod
    def _rule_matches(rule, risk_score):
        condition = rule.condition_definition or {}
        min_tier = condition.get("min_tier")
        if min_tier:
            return TIER_ORDER.get(risk_score.risk_tier, 0) >= TIER_ORDER.get(min_tier, 99)
        return False

    def _has_open_alert(self, employee_id, rule_id):
        existing = (
            self.session.query(Alert)
            .filter(
                Alert.employee_id == employee_id,
                Alert.alert_rule_id == rule_id,
                Alert.status.in_(OPEN_STATUSES),
            )
            .first()
        )
        return existing is not None

    def evaluate_employee(self, employee_id):
        risk_score = self._latest_risk_score(employee_id)
        if not risk_score:
            return []

        active_rules = self.session.query(AlertRule).filter_by(is_active=True).all()
        matching_rules = [r for r in active_rules if self._rule_matches(r, risk_score)]

        if not matching_rules:
            return []

        # Fire only the single highest-severity matching rule. Without this, one
        # critical-tier employee triggers one alert per rule that happens to
        # technically apply (e.g. both "high" and "critical" thresholds at once)
        # -- exactly the alert-fatigue problem the architecture doc warned about.
        # One real incident should produce one alert, not one per matching rule.
        rule = max(matching_rules, key=lambda r: TIER_ORDER.get(r.severity, 0))

        if self._has_open_alert(employee_id, rule.id):
            return []

        alert = Alert(
            employee_id=employee_id,
            alert_rule_id=rule.id,
            risk_score_id=risk_score.id,
            severity=rule.severity,
            status="new",
        )
        self.session.add(alert)
        self.session.flush()

        self.audit_service.log_action(
            action="alert_created",
            entity_type="alert",
            entity_id=alert.id,
            details={"employee_id": employee_id, "rule": rule.name, "severity": rule.severity},
        )
        self.session.commit()
        return [alert]

    def evaluate_all(self):
        from app.models.employee import Employee

        all_created = []
        for emp in self.session.query(Employee).all():
            all_created.extend(self.evaluate_employee(emp.id))
        return all_created

    def acknowledge(self, alert_id, user_id):
        alert = self.session.get(Alert, alert_id)
        if not alert:
            return None

        alert.status = "acknowledged"
        alert.acknowledged_by = user_id
        alert.acknowledged_at = datetime.utcnow()
        self.session.commit()

        self.audit_service.log_action(
            action="alert_acknowledged",
            user_id=user_id,
            entity_type="alert",
            entity_id=alert.id,
        )
        return alert
