"""Password storage (issue #11, finding F6): hashes only, never plaintext."""
import re
import shutil
import sqlite3

import pytest
from werkzeug.security import generate_password_hash

import legacy_harness
from helpers import USERS, flashes

HASH = re.compile(r"^(pbkdf2:sha256:\d+\$[^$]+\$[0-9a-f]{64}|scrypt:\d+:\d+:\d+\$[^$]+\$[0-9a-f]+)$")


def _users(path):
    conn = sqlite3.connect(path)
    try:
        return dict(conn.execute("SELECT login, password FROM user_store"))
    finally:
        conn.close()


def _login(client, username, password):
    return flashes(client.post("/login", data={"username": username, "password": password}, follow_redirects=True))


def test_test_database_stores_only_hashes(db_path):
    assert all(HASH.match(stored) for stored in _users(db_path).values())


def test_hashed_password_logs_in(client, query):
    query("INSERT INTO user_store (login, password) VALUES (?, ?)", ("hash0001@A", generate_password_hash("Hash@1234A")))
    assert ("success", "Login successful!") in _login(client, "hash0001@A", "Hash@1234A")


def test_plaintext_row_is_never_compared(client, query):
    """A legacy plaintext row must not log in: it has to be migrated first."""
    query("INSERT INTO user_store (login, password) VALUES ('plain001@A', 'Plain@123A')")
    assert ("danger", "Invalid credentials!") in _login(client, "plain001@A", "Plain@123A")


def test_the_stored_hash_itself_is_not_a_password(client, db_path):
    login_name = USERS["desk"][0]
    stored = _users(db_path)[login_name]
    assert ("success", "Login successful!") not in _login(client, login_name, stored)


def test_seed_demo_stores_hashes(legacy, tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD_DESK", "Desk@2026x")
    path = tmp_path / "seeded.db"
    legacy_harness.point_engine_at(path)
    legacy["db"].session.remove()
    try:
        runner = legacy["app"].test_cli_runner()
        runner.invoke(args=["init-db"])
        assert runner.invoke(args=["seed-demo"]).exit_code == 0
    finally:
        legacy["db"].session.remove()
        legacy["db"].engine.dispose()
        legacy_harness.point_engine_at(legacy_harness.template_path())
    stored = _users(path)
    assert stored["demo0001@A"] != "Desk@2026x"
    assert all(HASH.match(value) for value in stored.values())


# --- migration of an existing (legacy, plaintext) database ---------------------


@pytest.fixture
def plaintext_db(legacy, tmp_path):
    """A copy of the legacy-format database where passwords are stored in plaintext."""
    path = tmp_path / "legacy.db"
    shutil.copyfile(legacy_harness.template_path(), path)
    conn = sqlite3.connect(path)
    conn.executemany("UPDATE user_store SET password = ? WHERE login = ?", [(pw, lg) for lg, pw in USERS.values()])
    conn.commit()
    conn.close()
    legacy_harness.point_engine_at(path)
    legacy["db"].session.remove()
    yield path
    legacy["db"].session.remove()
    legacy["db"].engine.dispose()
    legacy_harness.point_engine_at(legacy_harness.template_path())


def test_migration_backs_up_then_hashes_every_plaintext_password(legacy, plaintext_db):
    original = plaintext_db.read_bytes()
    result = legacy["app"].test_cli_runner().invoke(args=["migrate-passwords"])
    assert result.exit_code == 0, result.output
    backups = list(plaintext_db.parent.glob("legacy.db.bak-*"))
    assert len(backups) == 1
    assert backups[0].read_bytes() == original
    stored = _users(plaintext_db)
    assert all(HASH.match(value) for value in stored.values())
    client = legacy["app"].test_client()
    assert ("success", "Login successful!") in _login(client, *USERS["pharmacy"])
    assert "%d password(s) hashed" % len(USERS) in result.output


def test_migration_is_idempotent(legacy, plaintext_db):
    runner = legacy["app"].test_cli_runner()
    runner.invoke(args=["migrate-passwords"])
    after_first = plaintext_db.read_bytes()
    second = runner.invoke(args=["migrate-passwords"])
    assert second.exit_code == 0
    assert "0 password(s) hashed" in second.output
    assert plaintext_db.read_bytes() == after_first
    assert len(list(plaintext_db.parent.glob("legacy.db.bak-*"))) == 1  # no backup when nothing changes


def test_login_view_does_not_filter_on_the_password_column():
    import inspect

    from hms import Routes

    assert "password=request" not in inspect.getsource(Routes.main).replace(" ", "")
