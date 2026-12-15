"""Hospital Management System: application factory (issue #9).

    from hms import create_app
    app = create_app()             # profile from HMS_ENV (default: production)
    app = create_app("testing")    # explicit profile

`flask --app hms ...` / FLASK_APP=hms finds create_app automatically.
Importing this package does not create an app or touch a database.
"""

import os
from datetime import date

from flask import Flask

from hms.config import load_config
from hms.extensions import csrf, db


def create_app(config_name=None, environ=None, **overrides):
    """Build and configure a new application instance.

    ``config_name`` selects the profile (development | testing | production) and
    takes precedence over HMS_ENV; ``environ`` replaces os.environ as the source
    of settings (tests use it); keyword ``overrides`` are applied last.
    """
    environ = dict(os.environ if environ is None else environ)
    if config_name:
        environ["HMS_ENV"] = config_name

    app = Flask(__name__, instance_relative_config=True)
    app.config.update(load_config(environ))
    app.config.update(overrides)
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        # Default database: <repo>/instance/HMS.db (git-ignored), not a file
        # inside the package or the repository root.
        os.makedirs(app.instance_path, exist_ok=True)
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "HMS.db")

    db.init_app(app)
    csrf.init_app(app)

    # Imported here so that importing `hms` alone stays cheap and cycle-free.
    from hms import auth, billing, cli, diagnostics, ops, patients, pharmacy

    for blueprint in (auth.bp, patients.bp, pharmacy.bp, diagnostics.bp, billing.bp, ops.bp):
        app.register_blueprint(blueprint)
    cli.register(app)

    @app.context_processor
    def inject_now():
        return {"now": date.today()}

    return app
