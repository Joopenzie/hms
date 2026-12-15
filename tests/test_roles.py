"""Role migration (issue #12, finding F5): `flask upgrade-db` on a legacy database."""

import sqlite3

import pytest

import legacy_harness
from helpers import USERS, flashes


def _rows(path, sql):
    conn = sqlite3.connect(path)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


@pytest.fixture
def legacy_db(tmp_path):
    """A database as the legacy version left it: plaintext passwords, no role column."""
    path = tmp_path / "legacy.db"
    legacy_harness.build_database(path, legacy=True)
    conn = sqlite3.connect(path)
    conn.execute("INSERT INTO user_store (login, password) VALUES ('oddlogin1', 'Odd@12345Z')")
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def legacy_app(make_app, legacy_db):
    return make_app(legacy_db)


def test_upgrade_adds_role_column_and_assigns_roles_from_the_old_suffix(legacy_app, legacy_db):
    result = legacy_app.test_cli_runner().invoke(args=["upgrade-db"])
    assert result.exit_code == 0, result.output
    roles = dict(_rows(legacy_db, "SELECT login, role FROM user_store"))
    assert roles["desk0001@A"] == "registration_desk_executive"
    assert roles["pharm001@P"] == "pharmacy_executive"
    assert roles["diag0001@D"] == "diagnostic_executive"
    assert roles["oddlogin1"] is None  # unknown suffix: no role, reported for manual review
    assert "1 user(s) without a role: oddlogin1" in result.output
    assert len(list(legacy_db.parent.glob("legacy.db.bak-*"))) == 1


def test_upgraded_legacy_user_logs_in_with_the_migrated_role(legacy_app, legacy_db):
    legacy_app.test_cli_runner().invoke(args=["upgrade-db"])
    client = legacy_app.test_client()
    username, password = USERS["pharmacy"]
    response = client.post("/login", data={"username": username, "password": password}, follow_redirects=True)
    assert ("success", "Login successful!") in flashes(response)
    assert client.get("/IssueMedicine").status_code == 200
    assert client.get("/CreatePatient").status_code == 302


def test_upgrade_is_idempotent(legacy_app, legacy_db):
    runner = legacy_app.test_cli_runner()
    runner.invoke(args=["upgrade-db"])
    after_first = legacy_db.read_bytes()
    second = runner.invoke(args=["upgrade-db"])
    assert second.exit_code == 0, second.output
    assert "nothing to upgrade" in second.output
    assert legacy_db.read_bytes() == after_first
    assert len(list(legacy_db.parent.glob("legacy.db.bak-*"))) == 1


def test_seed_demo_assigns_roles(make_app, tmp_path):
    path = tmp_path / "seeded.db"
    runner = make_app(path).test_cli_runner()
    runner.invoke(args=["init-db"])
    runner.invoke(args=["seed-demo"])
    assert dict(_rows(path, "SELECT login, role FROM user_store")) == {
        "demo0001@A": "registration_desk_executive",
        "demo0001@P": "pharmacy_executive",
        "demo0001@D": "diagnostic_executive",
    }
