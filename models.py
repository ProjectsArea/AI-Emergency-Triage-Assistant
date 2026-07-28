# models.py
# SQLAlchemy ORM models for users and patient triage assessments.
# Tables: users, patients

from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from database import db


class User(UserMixin, db.Model):
    """Application user for login / session management."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    # Stores a hashed password (never store plain text)
    password = db.Column(db.String(255), nullable=False)

    def set_password(self, plain_password):
        """Hash and store a plain-text password."""
        self.password = generate_password_hash(plain_password)

    def check_password(self, plain_password):
        """Verify a plain-text password against the stored hash."""
        return check_password_hash(self.password, plain_password)

    def __repr__(self):
        return f"<User {self.username}>"


class Patient(db.Model):
    """Stores patient intake data and AI triage results."""

    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(120), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    symptoms = db.Column(db.Text, nullable=False)
    duration = db.Column(db.String(100), nullable=True)
    diseases = db.Column(db.Text, nullable=True)       # Existing diseases
    medications = db.Column(db.Text, nullable=True)    # Current medications

    # AI / agent output fields
    condition = db.Column(db.String(255), nullable=True)       # Probable condition
    severity = db.Column(db.String(50), nullable=True)         # Critical / High / Medium / Low
    recommendation = db.Column(db.Text, nullable=True)         # Suggested next action
    confidence = db.Column(db.String(20), nullable=True)       # Confidence score
    reasoning = db.Column(db.Text, nullable=True)              # AI reasoning summary

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Patient {self.patient_name} ({self.severity})>"
