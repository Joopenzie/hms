# Baseline: how every file in this folder was produced

Snapshot of the legacy system **before any code change**.

| | |
|---|---|
| Commit | `25d586797365b304a102d864ab5afe0c6918ac30` (upstream `ayushgd/hms` master, 2020-07-03) |
| Git tag | `v0-legacy-baseline` (pushed to the fork; rollback point) |
| Collected | 2026-12-15, Windows 11, Git Bash |
| Interpreter | Python 3.8.10 (see `run_attempt.txt` for why not a current Python) |
| Tools | pinned in [`requirements-metrics.txt`](../../../requirements-metrics.txt); exact versions in `environment.txt` |

All commands are run from the repository root. The repository folder must be
named `hms` because the legacy code imports itself as `from hms import app`.

## 1. Environments

```bash
# Attempt 1: current Python (fails at runtime, see run_attempt.txt)
py -3.15 -m venv C:/dev/venvs/legacy-py315
C:/dev/venvs/legacy-py315/Scripts/python -m pip install -r requirements.txt
C:/dev/venvs/legacy-py315/Scripts/python scripts/smoke_legacy.py

# Attempt 2: Python 3.8 (works) - this environment is used for all metrics
py -3.8 -m venv C:/dev/venvs/legacy-py38
C:/dev/venvs/legacy-py38/Scripts/python -m pip install --upgrade pip
C:/dev/venvs/legacy-py38/Scripts/python -m pip install -r requirements.txt -r requirements-metrics.txt
C:/dev/venvs/legacy-py38/Scripts/python scripts/smoke_legacy.py
```

Output of both attempts: `run_attempt.txt`.

## 2. Metrics

```bash
PY=/c/dev/venvs/legacy-py38/Scripts/python.exe
bash scripts/metrics.sh docs/evidence/baseline "$PY"
```

[`scripts/metrics.sh`](../../../scripts/metrics.sh) runs, in order:

| Step | Command (simplified) | Output |
|---|---|---|
| Complexity | `radon cc -s -a` / `-j` | `radon_cc.txt`, `radon_cc.json` |
| Maintainability | `radon mi -s` / `-j` | `radon_mi.txt`, `radon_mi.json` |
| Size | `radon raw -s` / `-j` | `radon_raw.txt`, `radon_raw.json` |
| Lint (default config) | `pylint hms` | `pylint.txt`, `pylint.json` |
| Lint (adjusted) | `pylint hms --ignored-classes=SQLAlchemy,scoped_session` | `pylint_adjusted.txt`, `pylint_adjusted.json` |
| Security (code) | `bandit -r .` | `bandit.txt`, `bandit.json` |
| Security (dependencies) | `pip-audit -r requirements.txt` | `pip_audit.txt`, `pip_audit.json` |
| Tests / coverage | `pytest --cov` if `tests/` exists | `coverage.txt` (no tests at baseline) |
| History | `git shortlog -sn`, `git rev-list --count` | `git_stats.txt` |
| Churn | `git log --name-only --format= \| sort \| uniq -c \| sort -rn` | `churn.txt` |
| Summary | `python scripts/metrics_summary.py docs/evidence/baseline` | `SUMMARY.md` |

Excluded from code metrics: `scripts/`, `tests/`, `docs/`, virtual environments,
templates and static files (non-Python). Tool exit codes: `tool_exit_codes.txt`
(non-zero means "found problems", not "tool crashed").

**Why two pylint scores.** With the default configuration 70 of the 81 errors are
`no-member` on `db.Column`, `db.Integer`, `db.session.commit`, ... Flask-SQLAlchemy
creates those attributes at runtime, so pylint cannot see them statically. These are
false positives, and the 5×error weight drives the score to 0.00. The adjusted run
ignores only the members of the `SQLAlchemy` and `scoped_session` classes; the 11
remaining errors are real (e.g. `no-self-argument`, `not-an-iterable`). Both scores
are reported and both will be compared before/after.

**pip-audit is date-dependent.** It queries the PyPI advisory database at run time.
New advisories appear over time, so re-running later can report more vulnerabilities
for the same pins. The baseline numbers are as of the collection date above.

## 3. Diagrams

```bash
export PATH="$PATH:/c/Program Files/Docker/Docker/resources/bin"   # Docker for rendering
bash scripts/diagrams.sh docs/evidence/baseline "$PY" HMS.db
```

| File | How |
|---|---|
| `packages_hms.mmd/.svg` | module dependency graph, `pyreverse -o mmd` |
| `classes_hms.mmd/.svg` | class diagram, `pyreverse -o mmd` |
| `er_physical.mmd/.svg` | `python scripts/er_from_sqlite.py HMS.db` (schema actually stored in the DB) |
| `er_logical.mmd/.png` | hand-written from `Models.py`/`Routes.py`, rendered with `minlag/mermaid-cli:11.4.2` |

## 4. Ad-hoc checks quoted in FINDINGS.md

```bash
# Row counts and declared foreign keys per table
python scripts/er_from_sqlite.py HMS.db --stats

# Users whose stored password equals the login (read-only)
python -c "import sqlite3; c=sqlite3.connect('file:HMS.db?mode=ro', uri=True); \
print(c.execute('select count(*), (select count(*) from user_store) from user_store where password=login').fetchone())"

# Hard-coded secrets ever added in history
git log -p HEAD | grep -E '^\+' | grep -iE 'secret_key|api[_-]?key' | sort -u

# Author identities (emails masked in FINDINGS.md)
git shortlog -sne HEAD

# Encoding of requirements.txt (first bytes FF FE = UTF-16 LE BOM)
head -c 4 requirements.txt | od -An -tx1
```
