from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token

from app.services.auth_service import AuthService
from app.services.audit_service import AuditService

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    audit_service = AuditService()

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    auth_service = AuthService()
    user = auth_service.authenticate(username, password)

    if not user:
        # Logged even though there's no valid user — a burst of these against
        # the same username (or many usernames) is exactly what a brute-force
        # or credential-stuffing attempt looks like in the audit trail.
        audit_service.log_action(
            action="login_failed",
            details={"attempted_username": username},
            ip_address=request.remote_addr,
        )
        return jsonify({"error": "invalid credentials"}), 401

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role.name, "username": user.username},
    )

    audit_service.log_action(
        action="login_success",
        user_id=user.id,
        ip_address=request.remote_addr,
    )

    return (
        jsonify(
            {
                "access_token": access_token,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "role": user.role.name,
                },
            }
        ),
        200,
    )
