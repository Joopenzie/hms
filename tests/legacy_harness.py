"""Test databases for the HMS test suite.

``build_database`` writes the legacy schema plus deterministic seed data to a
SQLite file. ``conftest.py`` builds one template per session and copies it for
every test; each test then gets its own application from ``create_app`` that
points at that copy.

Until #9 this module also patched Flask-SQLAlchemy's engine URI at import time:
the package created a global app and queried the database while being
imported (findings F15, F16), so the database had to be redirected before
anything imported ``hms``. With the application factory that seam is gone.
"""

import datetime
import sqlite3
from pathlib import Path

from helpers import DIAGNOSES, MEDICINES, PATIENTS, ROLE, TODAY, USERS, hashed

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def sqlite_uri(path: Path) -> str:
    return "sqlite:///" + Path(path).as_posix()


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
            "INSERT INTO patient_details"
            " (id, name, age, ssn_id, admission_date, bed_type, address, city, state, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (pid, name, age, ssn, (TODAY - datetime.timedelta(days=ago)).isoformat(), *rest)
                for pid, name, age, ssn, ago, *rest in PATIENTS
            ],
        )
        conn.commit()
    finally:
        conn.close()
