from flask import Blueprint, jsonify

from app.models.employee import Employee
from app.models.risk_score import RiskScore
from app.utils.decorators import require_role

employee_bp = Blueprint("employees", __name__)


@employee_bp.route("", methods=["GET"])
@require_role("admin", "analyst", "investigator", "auditor")
def list_employees():
    """
    Joins each employee with their most recent RiskScore row. Doing this as
    one query per employee (N+1) is a known, deliberate shortcut at this
    scale (5 employees) -- a real implementation with thousands of employees
    would use a single query with a window function or correlated subquery
    instead. Calling this out explicitly rather than pretending it scales.
    """
    employees = Employee.query.all()
    data = []
    for emp in employees:
        latest_score = (
            RiskScore.query.filter_by(employee_id=emp.id)
            .order_by(RiskScore.calculated_at.desc())
            .first()
        )
        data.append({
            "id": emp.id,
            "employee_code": emp.employee_code,
            "full_name": emp.full_name,
            "department": emp.department,
            "job_title": emp.job_title,
            "latest_score": latest_score.score if latest_score else None,
            "latest_tier": latest_score.risk_tier if latest_score else None,
            "latest_calculated_at": latest_score.calculated_at.isoformat() if latest_score else None,
        })
    return jsonify({"data": data}), 200
