"""The harness itself: the legacy app runs against a temporary database."""
import hashlib
from pathlib import Path

from helpers import MEDICINES

REPO_DB = Path(__file__).resolve().parents[1] / "HMS.db"


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def test_engine_points_at_the_per_test_database(legacy, app, db_path, query):
    engine_db = Path(legacy["db"].engine.url.database).resolve()
    assert engine_db == db_path.resolve()
    # Forms.py queried the DB while being imported (F16); it saw the test data.
    assert query("SELECT medicine_name FROM medicine ORDER BY id") == [(m[1],) for m in MEDICINES]


def test_committed_database_is_not_touched(client):
    before = _digest(REPO_DB)
    client.get("/login")
    assert _digest(REPO_DB) == before


def test_login_page_renders(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"login" in response.data.lower()


def test_import_time_queries_saw_the_test_data(legacy):
    """F16: Forms.py read the database at import. It must have read the test data."""
    from hms import Forms

    from helpers import DIAGNOSES

    assert [choice[0] for choice in Forms.add_diagnosis.lst] == [d[1] for d in DIAGNOSES]
