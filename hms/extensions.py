"""Flask extensions, created unbound and attached to an app in create_app (#9).

Keeping them here, not in hms/__init__.py, lets models and blueprints import
`db` without importing the application (no import cycle, finding F15).
"""

from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
# Every POST needs a token, including plain HTML forms that are not FlaskForms
# (issue #34). The testing profile switches it off via WTF_CSRF_ENABLED.
csrf = CSRFProtect()
