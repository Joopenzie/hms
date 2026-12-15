<p align="center">
  <img src="hms/static/img/logo.svg" alt="Logo" width="140" height="140">
</p>

# Hospital Management System (re-engineered)

A Flask web application for a hospital's registration desk, pharmacy and
diagnostics staff: register and update patients, issue medicines, record
diagnostic tests and produce the discharge bill.

This repository is a fork of [`ayushgd/hms`](https://github.com/ayushgd/hms)
(MIT licence, 2020, see [Credits](#credits)). It was re-engineered for the course
SFT7303 *Software Development Management and Reengineering*. The screens and URLs
are unchanged; the code, security, tests and delivery were rebuilt step by step.
Latest release: [v2.0.1](https://github.com/Joopenzie/hms/releases/tag/v2.0.1)
(the re-engineered version is [v2.0.0](https://github.com/Joopenzie/hms/releases/tag/v2.0.0));
changes are listed in [`CHANGELOG.md`](CHANGELOG.md).

| | Legacy (tag `v0-legacy-baseline`) | Now |
|---|---|---|
| Python | 3.8 only (end of life) | 3.12 |
| Known vulnerabilities (pip-audit) | 20 | 0 |
| Tests / line coverage | 0 / 0 % | 239 / 96.9 % |
| Passwords | plaintext | salted hashes |
| Roles | last character of the login | explicit `role` column, checked on every route |
| Concurrent users | shared module globals | per-user session state |
| Delivery | none | CI on every PR, Docker image, tagged releases |

Figures: [`docs/evaluation.md`](docs/evaluation.md), measured with
`scripts/metrics.sh` (raw output in [`docs/evidence/`](docs/evidence/)).

## Quick start (local)

Requires Python 3.12.

```sh
git clone https://github.com/Joopenzie/hms.git
cd hms
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # sets HMS_ENV=development for a local run
flask init-db                   # create the tables (instance/HMS.db, git-ignored)
flask seed-demo                 # demo users and a demo catalogue
flask run                       # http://localhost:5000
```

`flask seed-demo` prints each generated demo password once. To choose them, set
`DEMO_PASSWORD_DESK`, `DEMO_PASSWORD_PHARMACY` and `DEMO_PASSWORD_DIAGNOSTICS`
(10 characters, with a digit, an upper-case letter and a symbol).

## Quick start (Docker)

```sh
export SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
docker compose up --build -d                 # http://localhost:8000, health: /healthz
docker compose exec web flask seed-demo
```

The image runs gunicorn as a non-root user. The database lives on the volume
`hms-data` (`/data/HMS.db`).

## Demo accounts

| Login | Role | Pages |
|---|---|---|
| `demo0001@A` | registration desk executive | patients, billing, discharge |
| `demo0001@P` | pharmacy executive | issue medicines |
| `demo0001@D` | diagnostic executive | record diagnostic tests |

Passwords are not published; see `flask seed-demo` above.

## Configuration

Settings come from the environment; [`.env.example`](.env.example) lists them.

| Variable | Meaning | Default |
|---|---|---|
| `HMS_ENV` | `production`, `development` or `testing` | `production` |
| `SECRET_KEY` | session signing key; **required** in production | random in development |
| `DATABASE_URL` | SQLAlchemy URL | `sqlite:///<instance>/HMS.db` |
| `SESSION_COOKIE_SECURE` | send the session cookie over HTTPS only | `true` in production |

Production refuses to start without `SECRET_KEY` or with the Flask debugger on.

### Upgrading a 2020 database

```sh
flask upgrade-db     # backs up the file, adds the role column, hashes passwords
```

The command is idempotent. Password hashes cannot be reversed, so a rollback
means restoring the backup: see [`docs/rollback.md`](docs/rollback.md).

## Development

```sh
pip install -r requirements-dev.txt
python -m pytest                          # full suite (CI fails under 90 % coverage)
ruff check . && ruff format --check .     # lint and format
bash scripts/mutation_smoke.sh python     # 6 injected bugs, all must be caught
bash scripts/metrics.sh docs/evidence/after python    # radon, pylint, bandit, pip-audit, coverage
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs four jobs on every
push and pull request: `test`, `security`, `metrics` and `image`. Branch protection
requires `test` and `security` on `master`. A tag `vX.Y.Z` publishes a GitHub
Release with notes taken from `CHANGELOG.md`.

## Project structure

```text
hms/                    application package
  __init__.py           create_app(): config, extensions, blueprints
  config.py             environment-based profiles
  models.py, forms.py   ORM models, WTForms forms and validators
  cli.py                flask init-db / seed-demo / upgrade-db
  auth/                 login, logout, role_required
  patients/             create, search, update, delete, list (+ services.py)
  pharmacy/             issue medicines
  diagnostics/          record tests
  billing/              bill and discharge (+ services.py)
  ops/                  /healthz
  templates/, static/   the original UI
tests/                  characterisation, unit, security and isolation tests
scripts/                metrics, mutation smoke, Docker and rollback checks
docs/                   governance, strategy, evaluation, report, evidence
```

## Documentation

| Document | Content |
|---|---|
| [`docs/report/report.pdf`](docs/report/report.pdf) | technical report (source: [`report.md`](docs/report/report.md)) |
| [`docs/governance.md`](docs/governance.md) | problem, stakeholders, objectives, SDLC, backlog, estimates, risks |
| [`docs/modernization.md`](docs/modernization.md) | alternatives, decision matrix, target architecture |
| [`docs/evidence/baseline/FINDINGS.md`](docs/evidence/baseline/FINDINGS.md) | measured state of the legacy system (F1–F21) |
| [`docs/migration_log.md`](docs/migration_log.md) | dependency upgrade, step by step |
| [`docs/evaluation.md`](docs/evaluation.md) | before/after, success criteria, limitations |
| [`docs/rollback.md`](docs/rollback.md) | rollback plan; drill log in `docs/evidence/rollback_drill.txt` |
| [`docs/presentation_outline.md`](docs/presentation_outline.md), [`docs/demo_script.md`](docs/demo_script.md) | defence material |

## Credits

The original application was written in 2020 for the TCS Xplore case study by
RamVignesh B., Ayush Saini, Vibhor Aggarwal and Chittaranjan Sahu
([`ayushgd/hms`](https://github.com/ayushgd/hms)). It uses
[Bootstrap](https://getbootstrap.com), [jQuery](https://jquery.com),
[Bootstrap-Select](https://developer.snapappointments.com/bootstrap-select/) and
[State-City JS](https://github.com/ajayrandhawa/Indian-States-Cities-Database).
The re-engineering (2026) is by Nikita Stepanenko.

## License

MIT, see [`LICENSE`](LICENSE).
