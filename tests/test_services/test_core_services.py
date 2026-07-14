"""
Service-layer unit tests. These run pure Python against an in-memory
SQLite database -- no HTTP, no JWT, no Ganache, no joblib artifacts needed.
This is why business logic lives in services rather than inside route
handlers: services are trivially testable without spinning up an HTTP stack.
"""

import pytest
from datetime import datetime, timedelta

from app.extensions import db
from app.models.activity import Activity
from app.models.alert_rule import AlertRule
from app.services.auth_service import AuthService
from app.services.risk_scoring_service import RiskScoringService
from app.services.alert_service import AlertService
from app.services.investigation_service import InvestigationService
from app.services.audit_service import AuditService


class TestAuthService:
    def test_valid_credentials_return_user(self, app, admin_user):
        with app.app_context():
            service = AuthService()
            result = service.authenticate("test_admin", "testpass123")
            assert result is not None
            assert result.username == "test_admin"

    def test_wrong_password_returns_none(self, app, admin_user):
        with app.app_context():
            service = AuthService()
            result = service.authenticate("test_admin", "wrongpassword")
            assert result is None

    def test_nonexistent_user_returns_none(self, app):
        with app.app_context():
            service = AuthService()
            result = service.authenticate("nobody", "anypassword")
            assert result is None

    def test_inactive_user_returns_none(self, app, db, admin_user):
        with app.app_context():
            user = db.session.get(type(admin_user), admin_user.id)
            user.is_active = False
            db.session.commit()
            service = AuthService()
            result = service.authenticate("test_admin", "testpass123")
            assert result is None
            # Restore so other tests aren't affected
            user.is_active = True
            db.session.commit()


class TestRiskScoringService:
    def test_employee_with_no_activity_scores_zero(self, app, sample_employee):
        with app.app_context():
            service = RiskScoringService()
            score = service.calculate_score(sample_employee.id)
            assert score.rule_component == 0.0
            assert score.risk_tier == "low"

    def test_after_hours_activity_raises_score(self, app, db, sample_employee):
        with app.app_context():
            # Plant a cluster of after-hours events
            for i in range(5):
                db.session.add(Activity(
                    employee_id=sample_employee.id,
                    activity_type="login",
                    occurred_at=datetime.utcnow().replace(hour=23, minute=i),
                    resource="internal_system",
                ))
            db.session.commit()

            service = RiskScoringService()
            score = service.calculate_score(sample_employee.id)
            assert score.rule_component > 0

    def test_usb_activity_contributes_to_score(self, app, db, sample_employee):
        with app.app_context():
            db.session.add(Activity(
                employee_id=sample_employee.id,
                activity_type="usb",
                occurred_at=datetime.utcnow(),
                resource="USB_DEVICE_TEST",
                raw_metadata={"data_volume_mb": 1000},
            ))
            db.session.commit()

            service = RiskScoringService()
            score = service.calculate_score(sample_employee.id)
            assert score.factor_breakdown["usb_score"] > 0

    def test_score_tier_thresholds(self, app):
        with app.app_context():
            service = RiskScoringService()
            assert service._tier_for_score(0) == "low"
            assert service._tier_for_score(25) == "low"
            assert service._tier_for_score(26) == "medium"
            assert service._tier_for_score(50) == "medium"
            assert service._tier_for_score(51) == "high"
            assert service._tier_for_score(75) == "high"
            assert service._tier_for_score(76) == "critical"
            assert service._tier_for_score(100) == "critical"


class TestAlertService:
    def _seed_rule(self, db):
        rule = AlertRule.query.filter_by(name="test_critical_rule").first()
        if not rule:
            rule = AlertRule(
                name="test_critical_rule",
                description="Test rule",
                condition_definition={"min_tier": "critical"},
                severity="critical",
                is_active=True,
            )
            db.session.add(rule)
            db.session.commit()
        return rule

    def test_no_alert_created_for_low_risk_employee(self, app, db, sample_employee):
        with app.app_context():
            self._seed_rule(db)
            scoring = RiskScoringService()
            scoring.calculate_score(sample_employee.id)
            alert_service = AlertService()
            alerts = alert_service.evaluate_employee(sample_employee.id)
            # Low-risk employees should not trigger the critical threshold rule
            assert len(alerts) == 0

    def test_investigation_closes_with_valid_disposition(self, app, db, admin_user, sample_employee):
        with app.app_context():
            service = InvestigationService()
            inv = service.open_case(
                employee_id=sample_employee.id,
                opened_by_user_id=admin_user.id,
            )
            closed = service.close_case(inv.id, "false_positive", admin_user.id)
            assert closed.status == "closed"
            assert closed.disposition == "false_positive"

    def test_investigation_rejects_invalid_disposition(self, app, db, admin_user, sample_employee):
        with app.app_context():
            service = InvestigationService()
            inv = service.open_case(
                employee_id=sample_employee.id,
                opened_by_user_id=admin_user.id,
            )
            with pytest.raises(ValueError):
                service.close_case(inv.id, "made_up_disposition", admin_user.id)


class TestAuditService:
    def test_action_is_recorded(self, app, db, admin_user):
        with app.app_context():
            service = AuditService()
            log = service.log_action(
                action="test_action",
                user_id=admin_user.id,
                entity_type="test",
                entity_id=1,
                details={"key": "value"},
            )
            assert log.id is not None
            assert log.action == "test_action"
            assert log.user_id == admin_user.id

    def test_audit_log_works_without_user_id(self, app, db):
        """Failed login attempts must be loggable without a valid user_id."""
        with app.app_context():
            service = AuditService()
            log = service.log_action(
                action="login_failed",
                user_id=None,
                details={"attempted_username": "ghost"},
            )
            assert log.id is not None
            assert log.user_id is None
