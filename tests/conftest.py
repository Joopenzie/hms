"""Fixtures for the characterisation (golden-master) tests.

These tests pin down the CURRENT behaviour of the legacy application before any
refactoring (issue #5). They must keep passing, with unchanged assertions, after
every refactoring step. Known bugs are written as strict xfail tests that assert
the CORRECT behaviour; they turn green when the bug is fixed.

The database redirection happens earlier, in the ``legacy_harness`` plugin
(see its docstring for why it cannot live in a fixture). Here:

* each test gets its own copy of the template database;
* the module-level shared state in ``Routes.py`` (finding F4) is reset before
  each test, because it would otherwise leak from one test into the next.
"""
import shutil
import sqlite3
from pathlib import Path

import pytest

import legacy_harness

# Must happen before anything imports `hms` (see legacy_harness).
legacy_harness.install()


@pytest.fixture(scope="session")
def legacy():
    """The legacy package, already imported against the template database."""
    import hms
    from hms import Routes
    from hms.Config import db

    hms.app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    return {"app": hms.app, "db": db, "routes": Routes}


@pytest.fixture
def db_path(tmp_path) -> Path:
    path = tmp_path / "hms.db"
    shutil.copyfile(legacy_harness.template_path(), path)
    return path


@pytest.fixture
def app(legacy, db_path):
    legacy_harness.point_engine_at(db_path)
    legacy["db"].session.remove()
    routes = legacy["routes"]
    routes.pid, routes.issue_med, routes.add_test = 0, None, None
    yield legacy["app"]
    legacy["db"].session.remove()
    legacy_harness.point_engine_at(legacy_harness.template_path())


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
