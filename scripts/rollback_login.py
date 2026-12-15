"""Log in with Flask's test client against a given SQLite file (rollback drill, #20).

    python scripts/rollback_login.py legacy  <legacy_checkout_named_hms> <login> <password>
    python scripts/rollback_login.py current <db_file> <login> <password>

legacy:  imports the 2020 package from the checkout (its folder must be named
         ``hms``; it opens the HMS.db inside it). Needs the legacy stack (Python 3.8).
current: builds the app with create_app() on the given database file.

Prints "LOGIN OK" or "LOGIN FAILED" and exits 0 or 1. CSRF is disabled for the
test client only; the drill is about the data, not the form.
Kept Python 3.8 compatible (scripts/ruff.toml).
"""

import os
import sys


def legacy_app(checkout):
    sys.path.insert(0, os.path.dirname(os.path.abspath(checkout)))
    from hms import app  # the 2020 package: a global app with routes attached

    return app


def current_app(db_file):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from hms import create_app

    uri = "sqlite:///" + os.path.abspath(db_file).replace("\\", "/")
    return create_app("testing", environ={"HMS_ENV": "testing", "SECRET_KEY": "drill" * 8, "DATABASE_URL": uri})


def main(argv):
    if len(argv) != 5 or argv[1] not in ("legacy", "current"):
        print(__doc__, file=sys.stderr)
        return 2
    mode, target, login, password = argv[1:]
    app = legacy_app(target) if mode == "legacy" else current_app(target)
    app.config["WTF_CSRF_ENABLED"] = False
    response = app.test_client().post(
        "/login", data={"username": login, "password": password}, follow_redirects=True
    )
    ok = response.status_code == 200 and "Login successful" in response.get_data(as_text=True)
    print("%s app, %s: LOGIN %s" % (mode, login, "OK" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
