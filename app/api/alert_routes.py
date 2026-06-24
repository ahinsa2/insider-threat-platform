from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.alert import Alert
from app.services.alert_service import AlertService
from app.utils.decorators import require_role

alert_bp = Blueprint("alerts", __name__)


def _serialize_alert(alert):
    return {
        "id": alert.id,
        "employee_id": alert.employee_id,
        "employee_code": alert.employee.employee_code if alert.employee else None,
        "rule": alert.alert_rule.name if alert.alert_rule else None,
        "severity": alert.severity,
        "status": alert.status,
        "created_at": alert.created_at.isoformat() if alert.created_at else None,
    }


@alert_bp.route("", methods=["GET"])
@require_role("admin", "analyst", "investigator", "auditor")
def list_alerts():
    """Everyone authenticated can see the alert queue, including the auditor --
    visibility into what's happening is different from being able to act on it."""
    status_filter = request.args.get("status")
    query = Alert.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    alerts = query.order_by(Alert.created_at.desc()).all()
    return jsonify({"data": [_serialize_alert(a) for a in alerts]}), 200


@alert_bp.route("/<int:alert_id>/acknowledge", methods=["POST"])
@require_role("admin", "analyst", "investigator")
def acknowledge_alert(alert_id):
    """Auditor is deliberately excluded -- read-only means read-only."""
    user_id = int(get_jwt_identity())
    service = AlertService()
    alert = service.acknowledge(alert_id, user_id)
    if not alert:
        return jsonify({"error": "alert not found"}), 404
    return jsonify({"data": _serialize_alert(alert)}), 200


@alert_bp.route("/<int:alert_id>/escalate", methods=["POST"])
@require_role("admin", "analyst", "investigator")
def escalate_alert(alert_id):
    """Turns an alert into a formal investigation -- this is what a Tier 1
    analyst's "escalate to investigation" permission actually does in practice."""
    from app.services.investigation_service import InvestigationService

    user_id = int(get_jwt_identity())
    alert = db.session.get(Alert, alert_id)
    if not alert:
        return jsonify({"error": "alert not found"}), 404

    inv_service = InvestigationService()
    investigation = inv_service.open_case(
        employee_id=alert.employee_id,
        opened_by_user_id=user_id,
        assigned_to=user_id,
        alert_id=alert.id,
    )
    return (
        jsonify({"data": {
            "investigation_id": investigation.id,
            "status": investigation.status,
            "alert_id": alert.id,
        }}),
        201,
    )
