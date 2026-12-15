"""Fixtures for the HMS tests.

The characterisation (golden-master) tests pin down the behaviour of the
legacy application (issue #5). They must keep passing, with unchanged
assertions, after every refactoring step. Known bugs are written as strict
xfail tests that assert the CORRECT behaviour; they turn green when fixed.

Since #9 every test gets a fresh application from ``create_app("testing")``
bound to its own copy of the template database (see ``legacy_harness``).
"""
import secrets
import shutil
import sqlite3
from pathlib import Path

import pytest

import legacy_harness
from hms import create_app
from hms.extensions import db

# Settings source for test apps: never the developer's real environment.
TEST_ENVIRON = {"HMS_ENV": "testing", "SECRET_KEY": secrets.token_hex(32)}


@pytest.fixture(scope="session")
def template_db(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("template") / "template.db"
    legacy_harness.build_database(path)
    return path


@pytest.fixture
def make_app():
    """Factory: ``make_app(path, **settings)`` returns a testing app bound to the SQLite file ``path``."""
    apps = []

    def make(path, **settings):
        app = create_app("testing", environ=TEST_ENVIRON,
                         SQLALCHEMY_DATABASE_URI=legacy_harness.sqlite_uri(path), **settings)
        apps.append(app)
        return app

    yield make
    for app in apps:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()  # db.get_engine(app) is gone in Flask-SQLAlchemy 3 (#15)


@pytest.fixture
def db_path(tmp_path, template_db) -> Path:
    path = tmp_path / "hms.db"
    shutil.copyfile(template_db, path)
    return path


@pytest.fixture
def app(make_app, db_path):
    return make_app(db_path)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_client(app):
    """Factory for additional, independent browser sessions (multi-user tests)."""
    return app.test_client


@pytest.fixture
def query(db_path):
    """Run SQL directly against the test database (bypasses the application's ORM).

    Used to arrange data that the UI cannot create and to assert the database state
    after an action. Each call is committed.
    """

    def run(sql, params=()):
        conn = sqlite3.connect(db_path)
        try:
            rows = conn.execute(sql, params).fetchall()
            conn.commit()
            return rows
        finally:
            conn.close()

    return run
