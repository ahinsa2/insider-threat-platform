from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.models.investigation import Investigation
from app.services.investigation_service import InvestigationService
from app.utils.decorators import require_role

investigation_bp = Blueprint("investigations", __name__)


def _serialize_investigation(inv):
    return {
        "id": inv.id,
        "employee_id": inv.employee_id,
        "employee_code": inv.employee.employee_code if inv.employee else None,
        "alert_id": inv.alert_id,
        "assigned_to": inv.assigned_to,
        "status": inv.status,
        "disposition": inv.disposition,
        "opened_at": inv.opened_at.isoformat() if inv.opened_at else None,
        "closed_at": inv.closed_at.isoformat() if inv.closed_at else None,
        "notes": [
            {
                "id": n.id,
                "author_id": n.author_id,
                "content": n.content,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in inv.notes
        ],
    }


@investigation_bp.route("", methods=["GET"])
@require_role("admin", "analyst", "investigator", "auditor")
def list_investigations():
    investigations = Investigation.query.order_by(Investigation.opened_at.desc()).all()
    return jsonify({"data": [_serialize_investigation(i) for i in investigations]}), 200


@investigation_bp.route("/<int:investigation_id>", methods=["GET"])
@require_role("admin", "analyst", "investigator", "auditor")
def get_investigation(investigation_id):
    inv = Investigation.query.get(investigation_id)
    if not inv:
        return jsonify({"error": "investigation not found"}), 404
    return jsonify({"data": _serialize_investigation(inv)}), 200


@investigation_bp.route("/<int:investigation_id>/notes", methods=["POST"])
@require_role("admin", "investigator")
def add_note(investigation_id):
    """Analyst can escalate an alert into a case, but actually working the
    case (notes, closing) is an Investigator/Tier 2-3 responsibility per the
    role design -- this is where that distinction actually gets enforced."""
    data = request.get_json() or {}
    content = data.get("content")
    if not content:
        return jsonify({"error": "content is required"}), 400

    user_id = int(get_jwt_identity())
    service = InvestigationService()
    note = service.add_note(investigation_id, user_id, content)
    return jsonify({"data": {"id": note.id, "content": note.content}}), 201


@investigation_bp.route("/<int:investigation_id>/close", methods=["POST"])
@require_role("admin", "investigator")
def close_investigation(investigation_id):
    data = request.get_json() or {}
    disposition = data.get("disposition")
    if not disposition:
        return jsonify({"error": "disposition is required"}), 400

    user_id = int(get_jwt_identity())
    service = InvestigationService()
    try:
        inv = service.close_case(investigation_id, disposition, user_id)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    if not inv:
        return jsonify({"error": "investigation not found"}), 404
    return jsonify({"data": _serialize_investigation(inv)}), 200
