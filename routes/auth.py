# routes/auth.py
# Authentication blueprint: landing, login, register, about, logout.
# Uses Flask-Login for session management.

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, login_user, logout_user

from database import db
from models import User

# Blueprint for public / auth-related pages
auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def landing():
    """Landing page with hero, intro, and features."""
    return render_template("landing.html")


@auth_bp.route("/about")
def about():
    """About page explaining Agentic AI, triage, and architecture."""
    return render_template("about.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    Login page.
    Default seeded account: admin / admin123
    """
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            flash("Welcome back — you are signed in.", "success")
            return redirect(url_for("dashboard.home"))

        flash("Invalid username or password.", "error")
        return render_template("login.html"), 401

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    Create a new user account, then sign them in automatically.
    Fields: username, password, confirm_password
    """
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        # Basic validation
        if len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("register.html")

        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        if User.query.filter_by(username=username).first():
            flash("That username is already taken. Try another.", "error")
            return render_template("register.html")

        # Create and persist the new user
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Account created successfully. Welcome!", "success")
        return redirect(url_for("dashboard.home"))

    return render_template("register.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Destroy the Flask session and return to the landing page."""
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.landing"))
