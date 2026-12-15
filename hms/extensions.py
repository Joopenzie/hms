"""Flask extensions, created unbound and attached to an app in create_app (#9).

Keeping them here, not in hms/__init__.py, lets models and blueprints import
`db` without importing the application (no import cycle, finding F15).
"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
