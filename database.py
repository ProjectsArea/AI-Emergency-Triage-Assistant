# database.py
# SQLAlchemy database instance shared across the application.
# Import `db` from this module when defining models or querying data.

from flask_sqlalchemy import SQLAlchemy

# Global SQLAlchemy object — initialized later in app.py with init_app()
db = SQLAlchemy()
