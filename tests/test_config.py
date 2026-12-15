"""Configuration and secrets (issue #7, findings F7-F9)."""

import re
from pathlib import Path

import pytest
from flask import Flask
from itsdangerous import BadSignature

from hms.config import ConfigError, load_config

REPO_DIR = Path(__file__).resolve().parents[1]
APP_SOURCES = sorted((REPO_DIR / "hms").rglob("*.py"))
# Keys that were committed at some point (F7: Config.py, F8: git history).
LEAKED_KEYS = ("hospitalMS", "jhbsdkjhaskdn")


def _session_serializer(settings):
    """The cookie signer a freshly started process would use with ``settings``."""
    flask_app = Flask("restart-check")
    flask_app.config.update(settings)
    return flask_app.session_interface.get_signing_serializer(flask_app)


def test_production_refuses_to_start_without_secret_key():
    with pytest.raises(ConfigError, match="SECRET_KEY"):
        load_config({"HMS_ENV": "production"})


def test_production_is_the_default_profile():
    with pytest.raises(ConfigError, match="SECRET_KEY"):
        load_config({})


@pytest.mark.parametrize("debug_env", [{"FLASK_DEBUG": "1"}, {"FLASK_ENV": "development"}])
def test_production_refuses_the_debugger(debug_env):
    with pytest.raises(ConfigError, match="debugger"):
        load_config(dict({"HMS_ENV": "production", "SECRET_KEY": "x" * 64}, **debug_env))


def test_production_settings_are_hardened():
    settings = load_config({"HMS_ENV": "production", "SECRET_KEY": "k" * 64})
    assert settings["SECRET_KEY"] == "k" * 64
    assert settings["DEBUG"] is False
    assert settings["SESSION_COOKIE_SECURE"] is True
    assert settings["SESSION_COOKIE_HTTPONLY"] is True
    assert settings["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_unknown_profile_is_rejected():
    with pytest.raises(ConfigError, match="HMS_ENV"):
        load_config({"HMS_ENV": "staging"})


def test_development_without_key_gets_a_random_one():
    with pytest.warns(UserWarning, match="SECRET_KEY"):
        first = load_config({"HMS_ENV": "development"})
    with pytest.warns(UserWarning):
        second = load_config({"HMS_ENV": "development"})
    assert first["DEBUG"] is True
    assert len(first["SECRET_KEY"]) >= 32
    assert first["SECRET_KEY"] != second["SECRET_KEY"]


def test_environment_overrides_database_and_cookie_flag():
    settings = load_config(
        {
            "HMS_ENV": "production",
            "SECRET_KEY": "k" * 64,
            "DATABASE_URL": "sqlite:////data/hms.db",
            "SESSION_COOKIE_SECURE": "false",
        }
    )
    assert settings["SQLALCHEMY_DATABASE_URI"] == "sqlite:////data/hms.db"
    assert settings["SESSION_COOKIE_SECURE"] is False


def test_sessions_survive_a_restart_when_secret_key_is_set():
    env = {"HMS_ENV": "production", "SECRET_KEY": "s" * 64}
    before = _session_serializer(load_config(env))
    after = _session_serializer(load_config(env))  # a new process, same env
    cookie = before.dumps({"pid": 7})
    assert after.loads(cookie) == {"pid": 7}


def test_sessions_do_not_survive_a_restart_without_secret_key():
    with pytest.warns(UserWarning):
        before = _session_serializer(load_config({"HMS_ENV": "development"}))
        after = _session_serializer(load_config({"HMS_ENV": "development"}))
    with pytest.raises(BadSignature):
        after.loads(before.dumps({"pid": 7}))


def test_running_app_uses_the_testing_profile(app):
    assert app.config["HMS_ENV"] == "testing"
    assert app.config["SECRET_KEY"]


@pytest.mark.parametrize("path", APP_SOURCES, ids=lambda p: p.name)
def test_no_secret_literal_in_application_code(path):
    source = path.read_text(encoding="utf-8")
    for key in LEAKED_KEYS:
        assert key not in source
    assert not re.search(r"SECRET_KEY\s*=\s*['\"]", source)
    assert not re.search(r"secret_key\s*=", source)
    assert "debug=True" not in source


def test_csrf_protection_stays_on_outside_tests():
    """#12 keeps CSRF enabled: only the testing profile switches it off."""
    for name in ("production", "development"):
        settings = load_config({"HMS_ENV": name, "SECRET_KEY": "k" * 64})
        assert settings.get("WTF_CSRF_ENABLED", True) is True
