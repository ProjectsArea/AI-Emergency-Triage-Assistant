# config.py
# Application configuration for AI Emergency Triage Assistant.
# Central place for Flask, database, and Ollama Cloud settings.

import os

from dotenv import load_dotenv

# Load variables from a local .env file (e.g. OLLAMA_API_KEY)
load_dotenv()

# Absolute path to the project root directory
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration used by the Flask app."""

    # Secret key used to sign session cookies (change in production)
    SECRET_KEY = os.environ.get("SECRET_KEY", "ai-emergency-triage-secret-key-2026")

    # SQLite database file stored inside the database/ folder
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "database", "triage.db")

    # Disable SQLAlchemy event system overhead we do not need
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Ollama Cloud (https://ollama.com) — not a local ollama serve instance
    OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "https://ollama.com")

    # API key from https://ollama.com — required for cloud access
    OLLAMA_API_KEY = os.environ.get("OLLAMA_API_KEY", "")

    # Cloud model name (examples: gpt-oss:120b, llama3.1, mistral)
    OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gpt-oss:120b")
