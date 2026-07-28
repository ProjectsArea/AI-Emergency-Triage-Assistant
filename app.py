# app.py
# Main entry point for the AI Emergency Triage Assistant.
# Creates the Flask app, wires up SQLAlchemy + Flask-Login, registers blueprints,
# and seeds the default admin user on first run.

import os

from flask import Flask
from flask_login import LoginManager

from config import Config
from database import db
from models import User
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp


def create_app():
    """Application factory — keeps setup modular and test-friendly."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Ensure the database directory exists before SQLAlchemy connects
    os.makedirs(os.path.join(app.root_path, "database"), exist_ok=True)

    # Initialize extensions
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"           # Redirect unauthorized users here
    login_manager.login_message_category = "error"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        """Flask-Login callback to reload a user from the session."""
        return db.session.get(User, int(user_id))

    # Register blueprints (separated route modules)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)

    # Create tables and seed default admin on startup
    with app.app_context():
        db.create_all()
        _seed_admin()

    return app


def _seed_admin():
    """Create default admin user if it does not already exist."""
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("Default admin user created: admin / admin123")


# Create the app instance for `flask run` or `python app.py`
app = create_app()


if __name__ == "__main__":
    # Run the development server (threaded so long AI calls don't freeze the UI)
    # Visit http://127.0.0.1:5001
    app.run(debug=True, host="127.0.0.1", port=5001, threaded=True)
