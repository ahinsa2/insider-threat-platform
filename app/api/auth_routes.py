from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token

from app.services.auth_service import AuthService

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    auth_service = AuthService()
    user = auth_service.authenticate(username, password)

    if not user:
        # Deliberately the same error for "no such user" and "wrong password" —
        # a different message for each would let an attacker enumerate valid
        # usernames just by watching which error comes back.
        return jsonify({"error": "invalid credentials"}), 401

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role.name, "username": user.username},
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
