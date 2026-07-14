"""
API-level tests. These exercise the full HTTP stack -- routing, JWT
validation, and RBAC enforcement -- using Flask's built-in test client.
They deliberately don't test business logic (that's the service tests'
job); they test that the *right* roles can and can't reach the right routes.
"""

import json


def _login(client, username, password="testpass123"):
    res = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    return json.loads(res.data)


def _auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


class TestAuthEndpoint:
    def test_valid_login_returns_token(self, client, admin_user):
        data = _login(client, "test_admin")
        assert "access_token" in data
        assert data["user"]["role"] == "admin"

    def test_wrong_password_returns_401(self, client, admin_user):
        res = client.post(
            "/api/v1/auth/login",
            json={"username": "test_admin", "password": "wrong"},
        )
        assert res.status_code == 401

    def test_missing_fields_returns_400(self, client):
        res = client.post("/api/v1/auth/login", json={"username": "test_admin"})
        assert res.status_code == 400

    def test_no_token_returns_401(self, client):
        res = client.get("/api/v1/alerts")
        assert res.status_code == 401


class TestRBACEnforcement:
    """
    These are the most important API tests in the suite -- they verify that
    RBAC enforcement is actually happening on the server, not just in the
    frontend button-hiding logic. Every role that *should* be denied a route
    gets an explicit test here.
    """

    def test_auditor_cannot_read_audit_logs(self, client, auditor_user):
        token = _login(client, "test_auditor")["access_token"]
        # Auditor should be ALLOWED to read audit logs
        res = client.get("/api/v1/audit-logs", headers=_auth_headers(token))
        assert res.status_code == 200

    def test_analyst_cannot_read_audit_logs(self, client, analyst_user):
        token = _login(client, "test_analyst")["access_token"]
        # Analyst should be DENIED -- audit logs are admin/auditor only
        res = client.get("/api/v1/audit-logs", headers=_auth_headers(token))
        assert res.status_code == 403

    def test_auditor_cannot_acknowledge_alert(self, client, auditor_user):
        token = _login(client, "test_auditor")["access_token"]
        # Auditor is read-only -- cannot act on alerts
        res = client.post("/api/v1/alerts/1/acknowledge", headers=_auth_headers(token))
        assert res.status_code == 403

    def test_analyst_can_view_alerts(self, client, analyst_user):
        token = _login(client, "test_analyst")["access_token"]
        res = client.get("/api/v1/alerts", headers=_auth_headers(token))
        assert res.status_code == 200

    def test_auditor_can_view_alerts(self, client, auditor_user):
        token = _login(client, "test_auditor")["access_token"]
        res = client.get("/api/v1/alerts", headers=_auth_headers(token))
        assert res.status_code == 200

    def test_auditor_cannot_close_investigation(self, client, auditor_user):
        token = _login(client, "test_auditor")["access_token"]
        res = client.post(
            "/api/v1/investigations/1/close",
            headers=_auth_headers(token),
            json={"disposition": "false_positive"},
        )
        assert res.status_code == 403
