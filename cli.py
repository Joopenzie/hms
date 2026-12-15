"""Database commands (issue #8, findings F6 and F10).

The repository no longer ships a database or demo passwords. A fresh clone is
set up with:

    flask init-db     # create the tables
    flask seed-demo   # demo users (one per role) and a demo medicine/test catalogue

Demo passwords are read from DEMO_PASSWORD_DESK, DEMO_PASSWORD_PHARMACY and
DEMO_PASSWORD_DIAGNOSTICS; a missing one is generated and printed once.
Both commands are idempotent: existing users and catalogue rows are kept.
"""
import os
import secrets
import string

import click

from hms import app
from hms.Config import db
from hms.Models import Diagnosis, Medicine, UserStore

# (login, environment variable). The last character of the login is the role
# (A = registration desk, P = pharmacy, D = diagnostics) until #12.
DEMO_USERS = (
    ("demo0001@A", "DEMO_PASSWORD_DESK"),
    ("demo0001@P", "DEMO_PASSWORD_PHARMACY"),
    ("demo0001@D", "DEMO_PASSWORD_DIAGNOSTICS"),
)
# Demo catalogue: (name, price, stock) and (name, price). Invented sample data.
DEMO_MEDICINES = (("Paracetamol", 20, 200), ("Amoxicillin", 60, 100), ("Ibuprofen", 35, 150))
DEMO_TESTS = (("Blood test", 300), ("X-ray", 800), ("MRI", 5000))

_SYMBOLS = "@#$%&*!"
_ALPHABET = string.ascii_letters + string.digits + _SYMBOLS
PASSWORD_LENGTH = 10  # the login form accepts exactly 10 characters


def password_is_valid(password):
    """The rules the login form enforces (Forms.pass_val + Length)."""
    return (
        len(password) == PASSWORD_LENGTH
        and " " not in password
        and any(c.isdigit() for c in password)
        and any(c.isupper() for c in password)
        and any(not c.isalnum() for c in password)
    )


def generate_password():
    while True:
        candidate = "".join(secrets.choice(_ALPHABET) for _ in range(PASSWORD_LENGTH))
        if password_is_valid(candidate):
            return candidate


@app.cli.command("init-db")
def init_db():
    """Create all tables (existing tables and data are kept)."""
    db.create_all()
    click.echo("Database ready: %s" % db.engine.url)


@app.cli.command("seed-demo")
def seed_demo():
    """Create demo users and a demo catalogue; print generated passwords once."""
    for login, env_var in DEMO_USERS:
        if UserStore.query.filter_by(login=login).first():
            click.echo("%s exists, password unchanged" % login)
            continue
        password = os.environ.get(env_var, "")
        if password and not password_is_valid(password):
            raise click.ClickException(
                "%s must be 10 characters with a digit, an uppercase letter and a symbol" % env_var)
        generated = not password
        password = password or generate_password()
        db.session.add(UserStore(login=login, password=password))
        click.echo("%s created, password %s" % (
            login, password + "  (generated, shown once)" if generated else "from " + env_var))
    for name, price, stock in DEMO_MEDICINES:
        if not Medicine.query.filter_by(medicine_name=name).first():
            db.session.add(Medicine(medicine_name=name, medicine_amount=price, medicine_quantity=stock))
    for name, price in DEMO_TESTS:
        if not Diagnosis.query.filter_by(test_name=name).first():
            db.session.add(Diagnosis(test_name=name, test_amount=price))
    db.session.commit()
    click.echo("Demo catalogue: %d medicines, %d tests" % (Medicine.query.count(), Diagnosis.query.count()))
