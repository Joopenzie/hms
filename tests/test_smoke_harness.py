"""The harness itself: the legacy app runs against a temporary database."""

import hashlib
from pathlib import Path

from helpers import MEDICINES

REPO_DIR = Path(__file__).resolve().parents[1]
# Places a real database could live: legacy root, package dir, instance folder (#9).
REAL_DBS = [REPO_DIR / "HMS.db", REPO_DIR / "hms" / "HMS.db", REPO_DIR / "instance" / "HMS.db"]


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def test_engine_points_at_the_per_test_database(app, db_path, query):
    from hms.extensions import db

    with app.app_context():
        engine_db = Path(db.engine.url.database).resolve()
    assert engine_db == db_path.resolve()
    # The seed data is what the app sees through this engine.
    assert query("SELECT medicine_name FROM medicine ORDER BY id") == [(m[1],) for m in MEDICINES]


def test_real_databases_are_not_touched(client):
    before = [_digest(path) for path in REAL_DBS]
    client.get("/login")
    assert [_digest(path) for path in REAL_DBS] == before


def test_login_page_renders(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"login" in response.data.lower()


def test_forms_read_the_test_database(app):
    """Form choices must come from the test database, never from a real HMS.db."""
    from hms import forms as Forms

    from helpers import DIAGNOSES

    with app.test_request_context():
        form = Forms.add_diagnosis()
    assert [choice[0] for choice in form.diagnosis.choices] == [d[1] for d in DIAGNOSES]


def test_forms_do_not_query_the_database_at_import():
    """F16 guard: a class body that queries would run once, at import."""
    import ast
    import inspect

    from hms import forms as Forms

    for node in ast.parse(inspect.getsource(Forms)).body:
        if isinstance(node, ast.ClassDef):
            for stmt in node.body:
                if isinstance(stmt, ast.FunctionDef):
                    continue
                attrs = {n.attr for n in ast.walk(stmt) if isinstance(n, ast.Attribute)}
                assert "query" not in attrs, "%s queries at import" % node.name
