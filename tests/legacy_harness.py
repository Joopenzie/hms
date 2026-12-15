"""Database redirection for the legacy test suite; ``install()`` is called when
``tests/conftest.py`` is imported, i.e. during collection.

It must run before any fixture. The repository root contains ``__init__.py``,
so pytest treats the root as a package and imports it when setting up the first
test, before that test's fixtures run. Until #8, that import made ``Forms.py``
query the database (finding F16); the engine must already point at the test
database by then, so nothing can read or create a real ``HMS.db``. With this
module every engine Flask-SQLAlchemy creates points at a temporary database
built from the legacy schema and deterministic seed data.

How the redirection works: Flask-SQLAlchemy 2.x calls
``_EngineConnector.get_uri()`` on every engine access and reconnects when the
URI changes. Patching that method lets the fixtures in ``conftest.py`` give each
test its own copy of the template database.
"""
import atexit
import datetime
import os
import secrets
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

from helpers import DIAGNOSES, MEDICINES, PATIENTS, ROLE, TODAY, USERS, hashed

REPO_DIR = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"

_STATE = {"uri": None, "template": None}


def build_database(path: Path, legacy: bool = False) -> None:
    """Create the schema and the deterministic seed data in ``path``.

    ``legacy=True`` reproduces a database as the legacy version left it:
    plaintext passwords (until #11) and no ``role`` column (until #12). It is
    the input for the migration tests. The default is the current format, the
    state ``flask migrate-passwords`` + ``flask migrate-roles`` produce.
    """
    conn = sqlite3.connect(path)
    try:
        conn.executescript((FIXTURES / "legacy_schema.sql").read_text(encoding="utf-8"))
        if legacy:
            conn.executemany("INSERT INTO user_store (login, password) VALUES (?, ?)", list(USERS.values()))
        else:
            conn.execute("ALTER TABLE user_store ADD COLUMN role VARCHAR(32)")
            conn.executemany(
                "INSERT INTO user_store (login, password, role) VALUES (?, ?, ?)",
                [(login, hashed(password), ROLE[key]) for key, (login, password) in USERS.items()],
            )
        conn.executemany(
            "INSERT INTO medicine (id, medicine_name, medicine_amount, medicine_quantity) VALUES (?, ?, ?, ?)",
            MEDICINES,
        )
        conn.executemany("INSERT INTO diagnosis (id, test_name, test_amount) VALUES (?, ?, ?)", DIAGNOSES)
        conn.executemany(
            "INSERT INTO patient_details (id, name, age, ssn_id, admission_date, bed_type, address, city, state, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (pid, name, age, ssn, (TODAY - datetime.timedelta(days=ago)).isoformat(), *rest)
                for pid, name, age, ssn, ago, *rest in PATIENTS
            ],
        )
        conn.commit()
    finally:
        conn.close()


def point_engine_at(path: Path) -> None:
    _STATE["uri"] = "sqlite:///" + Path(path).as_posix()


def template_path() -> Path:
    return _STATE["template"]


def _patch_flask_sqlalchemy() -> None:
    import flask_sqlalchemy

    def get_uri(self):  # replaces _EngineConnector.get_uri (Flask-SQLAlchemy 2.x)
        return _STATE["uri"]

    flask_sqlalchemy._EngineConnector.get_uri = get_uri  # pylint: disable=protected-access


def install() -> None:
    """Build the template database and redirect Flask-SQLAlchemy to it (idempotent)."""
    if _STATE["template"] is not None:
        return
    if "hms" in sys.modules:
        raise RuntimeError("hms was imported before the test database was redirected")
    if str(REPO_DIR.parent) not in sys.path:
        sys.path.insert(0, str(REPO_DIR.parent))  # the legacy code imports itself as `hms`
    workdir = Path(tempfile.mkdtemp(prefix="hms-tests-"))
    atexit.register(shutil.rmtree, workdir, ignore_errors=True)
    template = workdir / "template.db"
    build_database(template)
    _STATE["template"] = template
    _patch_flask_sqlalchemy()
    point_engine_at(template)
    os.environ.setdefault("HMS_ENV", "testing")  # Config.py reads both at import (#7)
    os.environ.setdefault("SECRET_KEY", secrets.token_hex(32))
