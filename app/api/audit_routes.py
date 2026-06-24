from flask import Blueprint, jsonify, request

from app.models.audit_log import AuditLog
from app.utils.decorators import require_role

audit_bp = Blueprint("audit", __name__)


@audit_bp.route("", methods=["GET"])
@require_role("admin", "auditor")
def list_audit_logs():
    """The clearest RBAC demonstration in the whole API: an analyst or
    investigator token gets a 403 here, full stop, regardless of what they're
    otherwise allowed to do. Verifying the process happened correctly is a
    different permission than being part of the process."""
    entity_type = request.args.get("entity_type")
    query = AuditLog.query
    if entity_type:
        query = query.filter_by(entity_type=entity_type)
    logs = query.order_by(AuditLog.created_at.desc()).limit(200).all()

    return (
        jsonify({"data": [
            {
                "id": log.id,
                "action": log.action,
                "user_id": log.user_id,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "details": log.details,
                "ip_address": log.ip_address,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ]}),
        200,
    )
