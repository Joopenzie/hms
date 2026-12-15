# Baseline findings (legacy system, tag `v0-legacy-baseline`)

Each finding was checked against the code or measured. **Status** shows how it
compares with the preliminary list in the project brief:
*confirmed*, *refined* (true, but the details differ), *new* (not in the brief), or
*rejected* (checked and not true). Commands: [`COMMANDS.md`](COMMANDS.md).
Numbers: [`SUMMARY.md`](SUMMARY.md).

## Headline numbers

| Metric | Baseline | Evidence |
|---|---|---|
| Python SLOC / LOC (5 modules) | 648 / 890 | `radon_raw.json` |
| Largest module | `Routes.py`: 429 SLOC, 592 LOC, 19 URL rules on 18 view functions | `radon_raw.json`, `grep -c '^@app.route' Routes.py` |
| Max cyclomatic complexity | 13 (`billing`) | `radon_cc.json` |
| Functions with CC > 10 | 3: `billing` 13, `update_result` 12, `pass_val.__call__` 11 | `radon_cc.json` |
| Lowest maintainability index | 31.93 (`Routes.py`) | `radon_mi.json` |
| pylint, default config | 0.00/10 (81 errors, 70 of them Flask-SQLAlchemy false positives) | `pylint.json` |
| pylint, Flask-SQLAlchemy members ignored | 5.34/10 (11 errors) | `pylint_adjusted.json` |
| bandit High / Medium / Low | 1 / 0 / 0 | `bandit.json` |
| Known vulnerabilities in dependencies | 20 in 5 of 12 packages | `pip_audit.json` |
| Tests / coverage | 0 / 0% | `coverage.txt` |
| Commits / git identities | 195 / 6 | `git_stats.txt` |
| Hotspot (churn × total CC) | `Routes.py` 8137; next `Forms.py` 1230 | `SUMMARY.md` |

## Findings

| # | Finding | Status | Where | Evidence |
|---|---|---|---|---|
| F1 | God file: all HTTP, business and persistence logic in `Routes.py` (429 SLOC, MI 31.93), touched by 79 of 195 commits. It is the top hotspot | confirmed | `Routes.py` | `radon_*.json`, `churn.txt` |
| F2 | High complexity: `billing` CC 13, `update_result` CC 12, `pass_val.__call__` CC 11 | confirmed | `Routes.py:514`, `Routes.py:220`, `Forms.py:49` | `radon_cc.txt` |
| F3 | pylint score. The brief quoted ≈4.95. Measured: 0.00 with the default config, 5.34 after ignoring Flask-SQLAlchemy dynamic members | refined | all modules | `pylint*.json`, `COMMANDS.md` |
| F4 | **Mutable module-level state** `pid`, `issue_med`, `add_test` (17 `global` declarations) is shared by all users and requests: one user's selected patient, medicine cart or test list is visible to and overwritten by another. `quantity` is declared but unused | confirmed | `Routes.py:9-12` | code; pylint `global-statement` ×11 + `global-variable-not-assigned` ×6 |
| F5 | Role is derived from the last character of the login (`session['user'][-1]`: A/D/P). A user named `...A` becomes an admin desk executive | confirmed | `Routes.py:23-36` | code |
| F6 | Plaintext passwords, compared in the SQL query. In the shipped DB all 6 users have password = login | confirmed | `Routes.py:54`, `Models.py:8` | `COMMANDS.md` §4 |
| F7 | Secret key. `Config.SECRET_KEY = "hospitalMS"` is **dead code** (the `Config` class is never used). The effective key is `os.urandom(24)`, so every restart logs everyone out, and several gunicorn workers would each have a different key | refined | `Config.py:6`, `__init__.py:5` | code |
| F8 | Another hard-coded key, `app.config['SECRET_KEY']="jhbsdkjhaskdn"`, is still in git history although it was removed from the code. Must be treated as compromised | new | git history | `COMMANDS.md` §4 |
| F9 | Debug mode. `app.run(debug=True)` is unreachable under `flask run` (it is inside `if __name__ == '__main__'`). Debug is really enabled by `FLASK_ENV=development` in `.flaskenv`, which turns on the interactive Werkzeug debugger (remote code execution if exposed). bandit B201 (High) flags the former | refined | `__init__.py:8`, `.flaskenv` | `bandit.txt` |
| F10 | Data and credentials in the repository: `HMS.db` (versioned in 36 commits), `HMS.db.sql`, `docs/LOGIN CREDENTIALS.docx`. Demo credentials are also printed in `README.md` | confirmed + extended | root, `docs/`, `README.md` | `churn.txt` |
| F11 | `requirements.txt` is UTF-16 LE with BOM. pip and pip-audit read it; many other tools and diff views do not | confirmed | `requirements.txt` | `od` in `COMMANDS.md` §4 |
| F12 | The 2020 stack does not run on current Python. On 3.15 the pins install (two are compiled from source), but the app crashes at startup: Werkzeug 1.0.1 uses `ast.Str`, removed in Python 3.14. It works on Python 3.8, which is itself end-of-life. *Correction (#15): this row first said "removed in 3.12"; measured on 3.12.10 the legacy stack passes all tests with ~68 000 DeprecationWarnings (`ast.Str`, `pkgutil.get_loader`, both removed in 3.14)* | refined | `requirements.txt` | `run_attempt.txt`, `../upgrade/step0_legacy_on_py312.txt` |
| F13 | 20 known vulnerabilities: Werkzeug 10, Jinja2 5, Flask 2, gunicorn 2, python-dotenv 1 | new (quantified) | `requirements.txt` | `pip_audit.json` |
| F14 | No tests, no CI, no Docker, no migration tooling | confirmed | — | `coverage.txt` |
| F15 | Cyclic imports `hms` ↔ `Routes` ↔ `Config` (pylint `cyclic-import` ×4); the package must be importable as `hms` | confirmed | package | `packages_hms.svg`, `pylint.txt` |
| F16 | **DB queries at import time.** `issue_medicine_form` and `add_diagnosis` query the DB in their class bodies. The package cannot be imported without a populated database, and the diagnosis list is frozen at server start | new | `Forms.py:168`, `Forms.py:181` | code |
| F17 | No referential integrity. The shipped DB has 0 foreign keys (the ORM declares 2). `patient_id` columns are never declared as keys, so deleting a patient leaves orphaned medicine and test records | new | `Models.py`, `HMS.db` | `er_physical.mmd`, `er_logical.png` |
| F18 | Crash paths (to be confirmed by characterisation tests): `billing` with an unknown bed type → `charges` unbound (500); `/medicine_update` and `/updatetest` before anything is added → iterating `None` (500) | new | `Routes.py:549-555`, `:390`, `:496` | code; pylint `not-an-iterable` |
| F19 | Medicine stock can go negative. Checked: the `check_med` validator rejects quantities above stock. Only a check-then-write race between concurrent users remains | **rejected** (race only) | `Forms.py:21-38` | code |
| F20 | Process artefacts from 2020 (product/sprint backlog, burndown, retrospective, Jira screenshot) are present and serve as the "as-is" process | confirmed | `docs/` | files |
| F21 | 6 git identities: `ayush`/`ayushgd` and `vibhor`/`vibh0012` appear to be the same people, so at least 4 distinct authors. The README says "a team of 5" | refined | history | `git_stats.txt` |

## Diagrams

- Module dependencies (shows the import cycles): `packages_hms.svg`
- Classes: `classes_hms.svg`
- Physical ER (generated from `HMS.db`): `er_physical.svg`
- Logical ER (relationships the code relies on): `er_logical.png`
