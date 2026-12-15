# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Each entry names its issue; the measured effect of every change is in
`docs/evidence/` (paths given where useful). A release is published by pushing a
tag `vX.Y.Z` on master: `.github/workflows/release.yml` runs the tests and
creates a GitHub Release whose notes are the matching section below.

## [Unreleased]

## [2.0.1] - 2026-12-15

### Fixed

- The admission date pre-filled on the create and update forms was the server's
  start-up date: the default was computed at import (#44).
- The custom field validators inherited from `FlaskForm` without being forms,
  and three of them replaced their default message with an empty one (#20; found
  by pylint in the evaluation, `docs/evidence/tests/validators_20.txt`).

### Security

- `flask upgrade-db` no longer formats a column name into its SQL; it uses two
  fixed statements (#20; bandit B608, Medium).

## [2.0.0] - 2026-12-15

Re-engineering of the 2020 application (course SFT7303). The user interface and
URLs are unchanged; operating it is not, hence the major version.

### Upgrade notes

- Python 3.12 is required (the 2020 stack ran on Python 3.8 only).
- `SECRET_KEY` must be set; production (`HMS_ENV`, the default) refuses to start
  without it or with the Flask debugger enabled. See `.env.example`.
- The database is no longer shipped. New installation: `flask init-db`, then
  `flask seed-demo`. Existing 2020 database: `flask upgrade-db` (one backup, then
  adds the `role` column and hashes plaintext passwords; safe to run twice).
- Demo logins and passwords changed: they come from `DEMO_PASSWORD_*` or are
  generated and printed once by `flask seed-demo`.

### Added

- Characterisation test suite of the legacy behaviour, known bugs as strict
  `xfail`, and a mutation smoke test (#5).
- Reproducible environment: pinned runtime and dev requirements, `.gitignore` (#6).
- Configuration profiles from the environment (`HMS_ENV`, `SECRET_KEY`,
  `DATABASE_URL`, `SESSION_COOKIE_SECURE`) (#7).
- `flask init-db`, `flask seed-demo`, `flask upgrade-db` (alias
  `migrate-passwords`) (#8, #11, #12).
- Explicit user role and `@role_required` on every protected view (#12).
- GitHub Actions CI with required `test` and `security` checks: coverage gate,
  mutation smoke, fresh-clone check, bandit, pip-audit, radon, Docker build (#18).
- CSRF protection for every POST form (#34).
- Dockerfile (non-root user, health check), `docker-compose.yml` and `/healthz` (#17).
- Billing and patient-update service modules with unit tests (#14).
- ruff lint and format check, and a CI gate against functions with CC > 10 (#16).
- This changelog and the tag-driven release workflow (#19).

### Changed

- Application factory `create_app()` and one blueprint per business area;
  cyclic imports removed (#9; `docs/evidence/structure/app_factory_9.txt`).
- Per-user workflow state moved from module globals into the session (#10).
- Dependencies upgraded to Flask 3.1, Werkzeug 3.1, SQLAlchemy 2.1,
  Flask-SQLAlchemy 3.1, WTForms 3.3 and gunicorn 27, one group at a time
  (#15; `docs/migration_log.md`).
- No function above cyclomatic complexity 10 (#14;
  `docs/evidence/structure/complexity_14.txt`).
- Module names in snake_case (#9) and the code formatted with ruff (#16).
- `/medicine_update` and `/updatetest` accept POST only (#34).

### Removed

- The committed SQLite database, its SQL dump and the credentials document (#8).
- The hard-coded secret key and the always-on debug mode (#7).

### Fixed

- The role was taken from the last character of the login, so any login ending
  in "A" became a desk executive (#12).
- Concurrent users overwrote each other's selected patient and cart (#10).
- HTTP 500 for an unknown bed type, an empty cart, no selected patient, and
  `GET /UpdatePatient2` (#13, #14).
- The bill showed "0:00:00" or "1 day, 0:00:00" instead of whole days for
  short stays (#14).

### Security

- Passwords stored as salted werkzeug hashes instead of plaintext (#11).
- Known vulnerabilities in the pinned dependencies (pip-audit) reduced to 0,
  and pip-audit now blocks CI (#15; `docs/evidence/upgrade/`).
- CSRF tokens on all state-changing requests (#34).

## [1.0.1] - 2020-07-03

Upstream release by the original authors (tag `v1.0.1`, ayushgd/hms). Not
documented upstream; this re-engineering starts from tag `v0-legacy-baseline`.

## [1.0.0] - 2020-07-02

Upstream release by the original authors (tag `v1.0.0`, ayushgd/hms).

[Unreleased]: https://github.com/Joopenzie/hms/compare/v2.0.1...HEAD
[2.0.1]: https://github.com/Joopenzie/hms/compare/v2.0.0...v2.0.1
[2.0.0]: https://github.com/Joopenzie/hms/compare/v0-legacy-baseline...v2.0.0
[1.0.1]: https://github.com/Joopenzie/hms/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/Joopenzie/hms/releases/tag/v1.0.0
