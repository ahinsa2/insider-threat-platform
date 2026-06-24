from functools import wraps

from flask_jwt_extended import jwt_required, get_jwt


def require_role(*allowed_roles):
    """
    Usage: @require_role("admin") or @require_role("admin", "investigator")

    This checks the role embedded in the JWT, server-side, on every request.
    RBAC enforced only in the frontend (hiding buttons) is not real RBAC — a
    request made directly against the API with a stolen or forged token must
    be denied here, regardless of what the UI would have shown that user.
    """

    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            user_role = claims.get("role")
            if user_role not in allowed_roles:
                return {"error": "Forbidden: insufficient role for this action"}, 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator
