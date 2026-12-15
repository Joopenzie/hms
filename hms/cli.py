"""Database commands (issue #8, findings F6 and F10).

The repository no longer ships a database or demo passwords. A fresh clone is
set up with:

    flask init-db     # create the tables
    flask seed-demo   # demo users (one per role) and a demo medicine/test catalogue

An existing database from the legacy version has plaintext passwords (F6) and
no role column (F5); `flask upgrade-db` fixes both once, after backing up the
file (#11, #12).

Demo passwords are read from DEMO_PASSWORD_DESK, DEMO_PASSWORD_PHARMACY and
DEMO_PASSWORD_DIAGNOSTICS; a missing one is generated and printed once.
Both commands are idempotent: existing users and catalogue rows are kept.
"""

import datetime
import os
import re
import secrets
import shutil
import string

import click
from flask.cli import with_appcontext
from sqlalchemy import text
from werkzeug.security import generate_password_hash

from hms.auth.decorators import DESK, DIAGNOSTICS, LEGACY_SUFFIX_ROLE, PHARMACY
from hms.extensions import db
from hms.models import Diagnosis, Medicine, UserStore

# (login, environment variable, role). Since #12 the role is stored explicitly;
# the A/P/D suffix is kept only so the demo logins stay recognisable.
DEMO_USERS = (
    ("demo0001@A", "DEMO_PASSWORD_DESK", DESK),
    ("demo0001@P", "DEMO_PASSWORD_PHARMACY", PHARMACY),
    ("demo0001@D", "DEMO_PASSWORD_DIAGNOSTICS", DIAGNOSTICS),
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


@click.command("init-db")
@with_appcontext
def init_db():
    """Create all tables (existing tables and data are kept)."""
    db.create_all()
    click.echo("Database ready: %s" % (db.engine.url,))  # URL is a tuple since SQLAlchemy 1.4


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Create demo users and a demo catalogue; print generated passwords once."""
    for login, env_var, role in DEMO_USERS:
        _seed_user(login, env_var, role)
    _seed_catalogue()
    db.session.commit()
    click.echo("Demo catalogue: %d medicines, %d tests" % (Medicine.query.count(), Diagnosis.query.count()))


def _seed_user(login, env_var, role):
    if UserStore.query.filter_by(login=login).first():
        click.echo("%s exists, password unchanged" % login)
        return
    password = os.environ.get(env_var, "")
    if password and not password_is_valid(password):
        raise click.ClickException("%s must be 10 characters with a digit, an uppercase letter and a symbol" % env_var)
    source = "from " + env_var
    if not password:
        password = generate_password()
        source = password + "  (generated, shown once)"
    user = UserStore(login=login, role=role)
    user.set_password(password)
    db.session.add(user)
    click.echo("%s created, password %s" % (login, source))


def _seed_catalogue():
    for name, price, stock in DEMO_MEDICINES:
        if not Medicine.query.filter_by(medicine_name=name).first():
            db.session.add(Medicine(medicine_name=name, medicine_amount=price, medicine_quantity=stock))
    for name, price in DEMO_TESTS:
        if not Diagnosis.query.filter_by(test_name=name).first():
            db.session.add(Diagnosis(test_name=name, test_amount=price))


# A werkzeug hash: "pbkdf2:sha256:<iterations>$<salt>$<hex>" (Werkzeug 1.x default)
# or "scrypt:<n>:<r>:<p>$<salt>$<hex>" (Werkzeug 3.x default, after #15).
_HASH = re.compile(r"^(pbkdf2:[a-z0-9]+:\d+|scrypt:\d+:\d+:\d+)\$[^$]+\$[0-9a-f]+$")


def is_password_hash(value):
    return bool(_HASH.match(value or ""))


def _sqlite_file():
    url = db.engine.url
    if url.drivername != "sqlite" or not url.database:
        raise click.ClickException("upgrade-db backs up SQLite files only; back up %s yourself" % (url,))
    return url.database


def _backup():
    source = _sqlite_file()
    backup = "%s.bak-%s" % (source, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    db.session.remove()
    db.engine.dispose()  # release the file before copying it
    shutil.copy2(source, backup)
    click.echo("Backup: %s" % backup)


@click.command("upgrade-db")
@with_appcontext
def upgrade_db():
    """Bring a database made by an older version up to date, after a backup.

    1. add the user_store.role column (#12) and fill it from the legacy login
       suffix (A/P/D); users with another suffix get no role and are listed;
    2. hash every plaintext password (#11).

    Idempotent: when nothing needs changing, no backup is made and the file is
    not touched.
    """
    has_role, rows = _read_users()
    plaintext, to_assign, without_role = _plan_upgrade(rows)
    if has_role and not plaintext and not to_assign:
        click.echo("nothing to upgrade")
    else:
        _backup()
        _apply_upgrade(has_role, to_assign, plaintext)
        click.echo("%d role(s) assigned from the legacy login suffix" % len(to_assign))
    click.echo("%d password(s) hashed, %d already hashed" % (len(plaintext), len(rows) - len(plaintext)))
    if without_role:
        click.echo("%d user(s) without a role: %s" % (len(without_role), ", ".join(without_role)))


_USERS_WITH_ROLE = "SELECT id, login, password, role FROM user_store ORDER BY id"
_USERS_WITHOUT_ROLE = "SELECT id, login, password, NULL FROM user_store ORDER BY id"


def _read_users():
    """Return (has_role_column, [(id, login, password, role or None), ...])."""
    # SQLAlchemy 2.0 style: explicit connections and text() for raw SQL (#15).
    with db.engine.connect() as conn:
        columns = {row[1] for row in conn.execute(text("PRAGMA table_info(user_store)"))}
        has_role = "role" in columns
        # Two fixed statements instead of formatting a column name into the SQL
        # (bandit B608, found by the after-metrics run in #20).
        query = _USERS_WITH_ROLE if has_role else _USERS_WITHOUT_ROLE
        rows = conn.execute(text(query)).fetchall()
    return has_role, rows


def _plan_upgrade(rows):
    """Split users into (plaintext passwords, roles to assign, users left without a role)."""
    plaintext = [(uid, pw) for uid, _, pw, _ in rows if not is_password_hash(pw)]
    to_assign = [
        (uid, LEGACY_SUFFIX_ROLE[login[-1:]])
        for uid, login, _, role in rows
        if role is None and login[-1:] in LEGACY_SUFFIX_ROLE
    ]
    without_role = [login for _, login, _, role in rows if role is None and login[-1:] not in LEGACY_SUFFIX_ROLE]
    return plaintext, to_assign, without_role


def _apply_upgrade(has_role, to_assign, plaintext):
    with db.engine.begin() as conn:  # one transaction
        if not has_role:
            conn.execute(text("ALTER TABLE user_store ADD COLUMN role VARCHAR(32)"))
            click.echo("role column added")
        for uid, role in to_assign:
            conn.execute(text("UPDATE user_store SET role = :role WHERE id = :id"), {"role": role, "id": uid})
        for uid, password in plaintext:
            conn.execute(
                text("UPDATE user_store SET password = :password WHERE id = :id"),
                {"password": generate_password_hash(password), "id": uid},
            )


@click.command("migrate-passwords")
@with_appcontext
def migrate_passwords():
    """Alias of upgrade-db, kept so the commands recorded for #11 still run."""
    click.get_current_context().invoke(upgrade_db)


def register(app):
    """Attach the commands to ``app`` (called by create_app)."""
    for command in (init_db, seed_demo, upgrade_db, migrate_passwords):
        app.cli.add_command(command)
