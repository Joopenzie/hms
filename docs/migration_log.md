# Dependency migration log (issue #15)

The 2020 stack was upgraded one dependency group per step. After every step the
full suite ran on Python 3.12 (`scripts/upgrade_step.sh`), and the output is saved in
`docs/evidence/upgrade/`. Each row lists every breaking change that was actually
met, and what was done about it. "None" means the suite passed with no code change.

Starting point (step 0, `step0_legacy_on_py312.txt`): the pinned stack runs on 3.12.10,
184 passed, 67 797 warnings (mostly `ast.Str` / `pkgutil.get_loader`, both removed in
Python 3.14). See the F12 correction in `docs/evidence/baseline/FINDINGS.md`.

| Step | Group | From → to | Breaking changes met | Fix | Tests | Warnings | pip-audit |
|---|---|---|---|---|---|---|---|
| 1 | Flask core | Flask 1.1.2→2.0.3, Werkzeug 1.0.1→2.0.3, Jinja2 2.11.2→3.0.3, MarkupSafe 1.1.1→2.0.1, itsdangerous 1.1.0→2.0.1, click 7.1.2→8.0.4 | None | — | 184 passed | 1 055 | 21 in 5 packages |
| 2 | Forms | WTForms 2.3.1→3.3.2, Flask-WTF 0.14.3→1.2.2 | (a) `wtforms.fields.html5` removed → `ImportError`. (b) `widgets.Input(input_type="number")` fails: `Input` has no `validation_attrs` (22 tests). (c) `IntegerField` now renders `type="number"` instead of `type="text"` (found by diffing rendered fields, not by tests). (d) `Length` now adds `minlength`/`maxlength` HTML attributes | (a) import `DateField` from `wtforms.fields`, `widgets` from `wtforms`. (b) `widgets.NumberInput()`, which renders the same `<input type="number">`. (c) `widget=TextInput()` on `ssn_id` and `patient_id` keeps the legacy markup. (d) kept: the login template has `novalidate`, so browsers ignore them | 184 passed | 991 | 21 in 5 packages |
| 3 | Database (bridge) | SQLAlchemy 1.3.18→1.4.54, Flask-SQLAlchemy 2.4.3→2.5.1, run with `SQLALCHEMY_WARN_20=1` | (a) `engine.url` is now a named tuple, so `"%s" % url` raised `TypeError` in `flask init-db` (2 tests). (b) `RemovedIn20Warning` for raw SQL strings and `Engine.execute()`, only in `hms/cli.py` (upgrade-db) | (a) format as `% (url,)`. (b) explicit `engine.connect()` / `engine.begin()` with `text()` and named parameters. The suite then passes with `RemovedIn20Warning` turned into errors | 184 passed | 989 | 21 in 5 packages |
| 4 | Flask 3 + database | Flask 2.0.3→3.1.3, Werkzeug 2.0.3→3.1.9, Jinja2 3.0.3→3.1.6, MarkupSafe 2.0.1→3.0.4, itsdangerous 2.0.1→2.2.0, click 8.0.4→8.5.1, Flask-SQLAlchemy 2.5.1→3.1.1, SQLAlchemy 1.4.54→2.1.10; new pins blinker 1.9.0, typing_extensions 4.16.0 | (a) `db.get_engine(app)` raises `KeyError` in Flask-SQLAlchemy 3 (146 test teardown errors; all 184 tests themselves passed). (b) `datetime.utcnow` default in `UserStore` warns on Python 3.12. (c) WTForms warns that `SelectField` choices as tuples go away in 3.4 | (a) `db.engine.dispose()` inside the app context (test fixture only). (b) `_utc_now()` returns the same naive UTC value. (c) deferred: WTForms is pinned to 3.3.2; recorded as a known risk for the next upgrade | 184 passed | 13 | 3 in 2 packages (gunicorn, python-dotenv) |
| 5 | Runtime tools | gunicorn 20.0.4→27.0.1, python-dotenv 0.13.0→1.2.4 | None | — | 184 passed | 13 | **0** |
