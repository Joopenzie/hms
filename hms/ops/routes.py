"""Health endpoint for container and load-balancer checks (issue #17).

Public by design: it reveals only "ok" or "unavailable", never error details.
"""

from flask import Blueprint, jsonify
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from hms.extensions import db

bp = Blueprint("ops", __name__)


@bp.route("/healthz")
def healthz():
    try:
        # Touches a real table, so a database without the schema is "unavailable".
        db.session.execute(text("SELECT 1 FROM user_store LIMIT 1"))
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(status="error", database="unavailable"), 503
    return jsonify(status="ok", database="ok")
