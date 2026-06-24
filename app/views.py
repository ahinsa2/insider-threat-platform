from flask import Blueprint, redirect, render_template, url_for

view_bp = Blueprint("views", __name__)


@view_bp.route("/")
def index():
    return redirect(url_for("views.login_page"))


@view_bp.route("/login")
def login_page():
    return render_template("login.html")


@view_bp.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")
