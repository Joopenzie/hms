"""Application configuration (issue #7, findings F7-F9).

Settings come from environment variables; nothing secret is written in code.

    HMS_ENV       development | testing | production (default: production)
    SECRET_KEY    signs the session cookie. Required in production; when it is
                  missing in development/testing a random key is generated, so
                  sessions do not survive a restart there.
    DATABASE_URL  SQLAlchemy URI (default: HMS.db in the Flask instance folder)
    SESSION_COOKIE_SECURE  true/false override (default: true in production)

``create_app`` (hms/__init__.py) applies these settings; this module does not
import Flask or touch an application, so it can be tested on its own.

Production refuses to start without SECRET_KEY or with the Flask debugger
switched on, so a misconfigured deployment fails fast instead of running
with a guessable key or an interactive debugger.
"""

import os
import secrets
import warnings

ENV_VAR = "HMS_ENV"
DEFAULT_ENV = "production"
_TRUE = {"1", "true", "yes", "on"}


class ConfigError(RuntimeError):
    """The environment does not describe a safe configuration."""


class BaseConfig:
    DEBUG = False
    TESTING = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True
    WTF_CSRF_ENABLED = False


class ProductionConfig(BaseConfig):
    SESSION_COOKIE_SECURE = True


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def _flag(value):
    return str(value).strip().lower() in _TRUE


def load_config(environ=None):
    """Return the settings dict for the environment described by ``environ``."""
    environ = os.environ if environ is None else environ
    name = _profile_name(environ)
    cls = CONFIGS[name]
    settings = {key: getattr(cls, key) for key in dir(cls) if key.isupper()}
    settings["HMS_ENV"] = name
    _apply_overrides(settings, environ)
    settings["SECRET_KEY"] = _secret_key(name, environ)
    _refuse_production_debugger(name, environ)
    return settings


def _profile_name(environ):
    name = environ.get(ENV_VAR, DEFAULT_ENV).strip().lower()
    if name not in CONFIGS:
        raise ConfigError("%s=%r is not one of %s" % (ENV_VAR, name, ", ".join(sorted(CONFIGS))))
    return name


def _apply_overrides(settings, environ):
    if environ.get("DATABASE_URL"):
        settings["SQLALCHEMY_DATABASE_URI"] = environ["DATABASE_URL"]
    if environ.get("SESSION_COOKIE_SECURE"):
        settings["SESSION_COOKIE_SECURE"] = _flag(environ["SESSION_COOKIE_SECURE"])


def _secret_key(name, environ):
    secret = environ.get("SECRET_KEY", "")
    if secret:
        return secret
    if name == "production":
        raise ConfigError("SECRET_KEY must be set in production (see .env.example)")
    warnings.warn("SECRET_KEY is not set; using a random key, sessions end on restart", stacklevel=2)
    return secrets.token_hex(32)


def _refuse_production_debugger(name, environ):
    debugger = _flag(environ.get("FLASK_DEBUG", "")) or environ.get("FLASK_ENV") == "development"
    if name == "production" and debugger:
        raise ConfigError("the Flask debugger must not be enabled in production")
