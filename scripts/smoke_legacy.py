"""Smoke test for the legacy (as-is) application.

Imports the `hms` package, then uses Flask's test client to:
  1. GET /login
  2. POST /login with the demo registration-desk account published in README.md
  3. GET /ViewAllPatients (requires the registration-desk role)

It only reads the database (login does not write), so the committed HMS.db
is left untouched.

Since #8 the tree has no HMS.db or published demo account, so this script is
meant for the baseline tag (`git checkout v0-legacy-baseline`). For the current
tree use `scripts/fresh_clone_check.sh`.

The legacy code uses absolute imports such as `from hms import app`, so the
directory that CONTAINS the repository folder (which must be named `hms`)
is put on sys.path below. Run from anywhere:

    python scripts/smoke_legacy.py
"""
import os
import platform
import sys
import traceback

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(REPO_DIR))
# Since #7 the app reads its settings from the environment; a local smoke run
# uses the development profile (random SECRET_KEY) unless told otherwise.
os.environ.setdefault("HMS_ENV", "development")


def main() -> int:
    print(f"python {platform.python_version()} on {platform.system()} {platform.release()}")
    try:
        import flask
        import flask_sqlalchemy
        import sqlalchemy
        import werkzeug

        print(
            f"flask {flask.__version__}, werkzeug {werkzeug.__version__}, "
            f"sqlalchemy {sqlalchemy.__version__}, flask_sqlalchemy {flask_sqlalchemy.__version__}"
        )
        from hms import app
    except Exception:  # noqa: BLE001 - we want to report any import failure
        print("IMPORT FAILED")
        traceback.print_exc(file=sys.stdout)
        return 1

    # CSRF is on in the legacy app; the test client cannot fetch tokens easily,
    # so it is disabled for this smoke run only.
    app.config["WTF_CSRF_ENABLED"] = False
    client = app.test_client()
    ok = True

    def check(label, response, expected_status, must_contain=None):
        nonlocal ok
        body = response.get_data(as_text=True)
        passed = response.status_code == expected_status and (
            must_contain is None or must_contain in body
        )
        ok &= passed
        print(f"[{'PASS' if passed else 'FAIL'}] {label}: HTTP {response.status_code}")

    try:
        check("GET /login", client.get("/login"), 200, "Login")
        check(
            "POST /login as 12345678@A",
            client.post(
                "/login",
                data={"username": "12345678@A", "password": "12345678@A"},
                follow_redirects=True,
            ),
            200,
            "Login successful",
        )
        check("GET /ViewAllPatients", client.get("/ViewAllPatients"), 200)
    except Exception:  # noqa: BLE001
        print("REQUEST FAILED")
        traceback.print_exc(file=sys.stdout)
        return 1

    print("SMOKE OK" if ok else "SMOKE FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
