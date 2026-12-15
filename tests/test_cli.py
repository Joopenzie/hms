"""`flask init-db` and `flask seed-demo` on an empty database (issue #8)."""
import re
import sqlite3

import pytest

import legacy_harness
from helpers import flashes

from hms.cli import DEMO_USERS, generate_password, password_is_valid


@pytest.fixture
def fresh(legacy, tmp_path, monkeypatch):
    """The app pointed at a database file that does not exist yet."""
    for _, env_var, _ in DEMO_USERS:
        monkeypatch.delenv(env_var, raising=False)
    path = tmp_path / "fresh.db"
    legacy_harness.point_engine_at(path)
    legacy["db"].session.remove()
    yield {"app": legacy["app"], "path": path, "runner": legacy["app"].test_cli_runner()}
    legacy["db"].session.remove()
    legacy["db"].engine.dispose()
    legacy_harness.point_engine_at(legacy_harness.template_path())


def _tables(path):
    conn = sqlite3.connect(path)
    try:
        return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        conn.close()


def _login(app, username, password):
    return app.test_client().post(
        "/login", data={"username": username, "password": password}, follow_redirects=True)


def test_init_db_creates_the_schema(fresh):
    result = fresh["runner"].invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    assert _tables(fresh["path"]) >= {
        "user_store", "patient_details", "medicine", "patient__medicine", "diagnosis", "patient_test"}


def test_fresh_clone_flow_gives_a_working_login(fresh):
    runner = fresh["runner"]
    assert runner.invoke(args=["init-db"]).exit_code == 0
    result = runner.invoke(args=["seed-demo"])
    assert result.exit_code == 0, result.output
    passwords = dict(re.findall(r"^(\S+@[APD]) created, password (\S+)", result.output, re.M))
    assert set(passwords) == {login for login, _, _ in DEMO_USERS}
    for login, password in passwords.items():
        assert ("success", "Login successful!") in flashes(_login(fresh["app"], login, password)), login
    assert ("danger", "Invalid credentials!") in flashes(_login(fresh["app"], "demo0001@A", "Wrong@Pas1"))


def test_seed_demo_is_idempotent_and_keeps_passwords(fresh):
    runner = fresh["runner"]
    runner.invoke(args=["init-db"])
    first = runner.invoke(args=["seed-demo"]).output
    second = runner.invoke(args=["seed-demo"])
    assert second.exit_code == 0
    assert "password unchanged" in second.output
    assert "generated" not in second.output
    conn = sqlite3.connect(fresh["path"])
    try:
        assert conn.execute("SELECT COUNT(*) FROM user_store").fetchone()[0] == len(DEMO_USERS)
        assert conn.execute("SELECT COUNT(*) FROM medicine").fetchone()[0] == 3
    finally:
        conn.close()
    assert "generated, shown once" in first


def test_seed_demo_takes_passwords_from_the_environment(fresh, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD_DESK", "Desk@2026x")
    fresh["runner"].invoke(args=["init-db"])
    result = fresh["runner"].invoke(args=["seed-demo"])
    assert "demo0001@A created, password from DEMO_PASSWORD_DESK" in result.output
    assert "Desk@2026x" not in result.output


def test_seed_demo_rejects_a_password_the_login_form_would_refuse(fresh, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD_DESK", "short")
    fresh["runner"].invoke(args=["init-db"])
    result = fresh["runner"].invoke(args=["seed-demo"])
    assert result.exit_code != 0
    assert "DEMO_PASSWORD_DESK" in result.output


def test_generated_passwords_meet_the_login_rules():
    samples = {generate_password() for _ in range(200)}
    assert all(password_is_valid(p) for p in samples)
    assert len(samples) == 200
