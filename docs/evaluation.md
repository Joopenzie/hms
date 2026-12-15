# Evaluation: before and after the re-engineering

Issue #20. Every number on this page comes from a file in `docs/evidence/`, named
in the "Source" column, and each of those files records the command that
produced it.

## 1. Method

- **Same script, same tools.** `scripts/metrics.sh` produced both snapshots:
  [`baseline/`](evidence/baseline/SUMMARY.md) on tag `v0-legacy-baseline` and
  [`after/`](evidence/after/SUMMARY.md) on commit 33f030b. The tool pins were not
  changed: radon 6.0.1, pylint 3.2.7, astroid 3.2.4, bandit 1.7.10, pip-audit 2.7.3
  (`environment.txt` in each folder).
- **What differs, by necessity.** The baseline ran on Python 3.8, because the 2020
  stack does not install on 3.12 (finding F12). The after run used Python 3.12. The
  baseline package was the repository root (5 files); the target package is `hms/`
  (22 files). pip-audit checks each version's own `requirements.txt`.
- **Two after runs.** The first run, on v2.0.0
  ([`after_run1/`](evidence/after_run1/README.md)), missed two success criteria (SC2
  and SC9, section 3). Those findings were fixed in #20, and the second run is the
  final one. Both runs are kept and reported here.

## 2. Before / after

| Metric | Before (2020 code) | After | Source |
|---|---|---|---|
| Python files analysed | 5 | 22 | `radon_raw.json` |
| LOC / SLOC | 890 / 648 | 1401 / 940 | `radon_raw.json` |
| Largest module (SLOC) | `Routes.py` 429 | `hms/forms.py` 158 | `radon_raw.json` |
| Functions / methods analysed | 41 | 77 | `radon_cc.json` |
| Average CC (functions) | 3.66 | 2.94 | `radon_cc.json` |
| Average CC (radon `-a`, all blocks) | 3.31 (A) | 2.78 (A) | `radon_cc.txt` |
| Max CC | 13 (`billing`) | 9 (`_plan_upgrade`) | `radon_cc.json` |
| Functions with CC > 10 | 3 | 0 | `radon_cc.json` |
| Lowest maintainability index (file) | 31.93 (`Routes.py`) | 51.61 (`hms/forms.py`) | `radon_mi.json` |
| pylint, default configuration | 0.00/10, 290 messages | 8.09/10, 140 messages | `pylint.json` |
| pylint, Flask-SQLAlchemy members ignored | 5.34/10, 220 messages | 8.09/10, 140 messages | `pylint_adjusted.json` |
| pylint errors / warnings (adjusted) | 11 / 36 | 0 / 2 | `pylint_adjusted.json` |
| bandit High / Medium / Low | 1 / 0 / 0 | 0 / 0 / 0 | `bandit.json` |
| Dependencies audited (incl. transitive) | 12 | 14 | `pip_audit.json` |
| Known vulnerabilities | 20 in 5 packages | 0 | `pip_audit.json` |
| Tests | 0 | 239 passed, 0 failed, 0 skipped | `coverage.txt`, `junit.xml` |
| Line coverage | 0 % (no tests) | 96.9 % | `coverage.json` |
| Mutation smoke (6 injected bugs) | — (no tests; 6/6 once #5 added tests) | 6/6 killed | `tests/legacy_mutation_smoke.txt`, `structure/complexity_14.txt` |
| CI | none (F14) | 4 jobs; last master run 126 s wall time | `ci/ci_timings_20.txt` |
| Container image | none | 229 MB, non-root, health check | `docker/docker_17.txt` |

Reading the table:

- **The code grew** (SLOC 648 → 940), and that is intended. The new code is
  configuration profiles, CLI commands for setup and migration, role decorators,
  services, a health endpoint and CSRF handling. None of this existed. The largest
  module shrank from 429 to 158 SLOC. Average and maximum complexity went down.
- **pylint default vs adjusted:** in 2020 the gap (0.00 vs 5.34) was false
  `no-member` errors from Flask-SQLAlchemy 2. On Flask-SQLAlchemy 3 the two
  configurations give the same result, so the score is no longer an artefact of the
  tool setup.
- **What pylint still reports** is 116 convention messages: line length over pylint's
  default of 100, missing docstrings, and legacy class names such as
  `Patient_details`. There are also 22 refactor hints. None is an error.

### Maintainability index per file

| Before | MI | After (lowest five) | MI |
|---|---|---|---|
| `Routes.py` | 31.93 | `hms/forms.py` | 51.61 |
| `Forms.py` | 45.84 | `hms/cli.py` | 52.26 |
| `Models.py` | 68.52 | `hms/patients/routes.py` | 53.51 |
| `Config.py` | 94.85 | `hms/pharmacy/routes.py` | 61.46 |
| `__init__.py` | 97.18 | `hms/billing/routes.py` | 61.69 |

All 27 files, before and after, are rank A. The full per-file list is in each
`SUMMARY.md`.

## 3. Success criteria (governance.md section 3)

| # | Criterion | Target | Result | Met | Evidence |
|---|---|---|---|---|---|
| SC1 | No plaintext password stored or compared; no secret literal | 0 | no match for secret literals or plaintext comparison in `hms/`; password tests pass | yes | `evaluation_checks_20.txt`, `security/passwords_11_*.txt`, `security/config_secrets_7.txt` |
| SC2 | bandit High / Medium | 0 / 0 | 0 / 0 (first after run: 0 / 1) | yes | `after/bandit.json`, `after_run1/bandit.json` |
| SC3 | Known vulnerabilities | 0 | 0 | yes | `after/pip_audit.json` |
| SC4 | Two-client isolation test passes | passes | 3 of 3 two-client tests pass (desk, pharmacy, diagnostics) | yes | `evaluation_checks_20.txt` |
| SC5 | Role from an explicit field, enforced per route | tested per route | 62 access/role tests pass | yes | `evaluation_checks_20.txt`, `security/roles_12_*.txt` |
| SC6 | All characterisation tests green | 100 % | 239 passed, no `xfail` left | yes | `evaluation_checks_20.txt` |
| SC7 | Line coverage | ≥ 70 % | 96.9 % | yes | `after/coverage.json` |
| SC8 | Functions with CC > 10 | 0 | 0 | yes | `after/radon_cc.json`, `structure/complexity_14.txt` |
| SC9 | pylint (adjusted) | ≥ 8.0 | 8.09 (first after run: 7.66) | yes, after fixes in #20 | `after/pylint_adjusted.json`, `after_run1/pylint_adjusted.json` |
| SC10 | Largest module SLOC | < 200 | 158 | yes | `after/radon_raw.json` |
| SC11 | Supported Python, CI green on master | 3.12, green | 3.12; master run 49564894930: 4/4 jobs success | yes | `ci/ci_timings_20.txt`, `upgrade/` |
| SC12 | One-command start and a rehearsed rollback | done, logged | `docker compose up` checked; rollback drill A, B, C passed | yes | `docker/docker_17.txt`, `rollback_drill.txt` |

### SC2 and SC9: met only after the first evaluation run

The first after run is honest evidence that two criteria were **not** met on v2.0.0:

- **SC2.** bandit reported one Medium finding (B608), because `flask upgrade-db`
  formatted a column name into a SELECT. The value was one of two constants, so it
  could not be injected, but this is the pattern bandit flags. Fix: two fixed
  statements (commit 357ac38).
- **SC9.** pylint gave 7.66. Its 6 errors and 4 of its warnings came from a real
  design defect: the four custom validators inherited from `FlaskForm` without
  being forms. Three of them also overwrote their default message with the empty
  one they were given. A test was written first; it failed 7 times on the old code
  (`tests/validators_20.txt`). The validators are now plain callables, and the HTML
  of every form is unchanged (commit 33f030b). Score 8.09.

Style-only messages (docstrings, line length, `no-else-return`) were deliberately
left alone. Fixing them would raise the number without changing the code's quality.

## 4. Process: estimates vs actuals

Closed issues with both values: 23.02 h estimated (PERT), 2.66 h recorded. Ratio:
0.12 ([`governance/estimates_vs_actuals.txt`](evidence/governance/estimates_vs_actuals.txt)).

The recorded value is AI-pair wall time between pull requests. It leaves out
review, waiting for merge approval, and any work started before the window, so it
is a lower bound. The PERT figures assumed a student working alone. The gap says
the estimates were calibrated for the wrong way of working, not that the work was
smaller. The report discusses this under governance.

## 5. Security and migration risks that remain

| Risk | Status | Mitigation / recommendation |
|---|---|---|
| Password hashing is irreversible | by design | rollback only through the backup (`rollback.md`); the backup is made automatically by `upgrade-db` |
| `flask upgrade-db` on a live database | open | stop the app first; the command makes one backup and is idempotent (`security/roles_12_green.txt`) |
| Session cookie over plain HTTP in the compose demo | accepted for the demo | `SESSION_COOKIE_SECURE=true` behind HTTPS (production default) |
| No login rate limiting, no MFA | open | out of scope; recommended next step |
| No audit trail of who changed which patient | open | out of scope; needed for real clinical use |
| WTForms 3.4 removes tuple choices | known (migration log, step 4) | change `SelectField` choices before upgrading WTForms past 3.3 |

## 6. Limitations

- **SQLite.** It is fine for a demo and a single small site, but not for many
  concurrent writers. The session-based state (#10) removed the shared-memory
  bug, not the database limit.
- **No schema migration tool.** `flask upgrade-db` handles the one 2020 → 2.0
  migration. Future schema changes need Alembic (Flask-Migrate).
- **Default admission date is computed once.** Found during this evaluation and
  not fixed: `Patient_create` and `Patient_update` use
  `default=datetime.date.today()`, which is evaluated when the module is imported.
  In a long-running process the pre-filled date stays the start-up date. The fix
  is to pass the function (`default=datetime.date.today`) with a test; it is
  listed as a follow-up.
- **Tests run in Flask's test client.** There is no browser end-to-end test. The
  Docker check and the rollback drill log in over real HTTP, with a CSRF token, but
  cover only a few pages.
- **The mutation smoke test uses 6 hand-written mutations**, not a full mutation
  testing run.
- **Legacy naming and texts are kept** (class names such as `Patient_details`,
  messages with typos such as "intiated"). Changing them would change the
  behaviour that the characterisation tests pin. This is most of pylint's
  remaining convention messages.

## 7. Recommendations

1. Fix the admission-date default (section 6).
2. Add Flask-Migrate before the next schema change, and move to PostgreSQL for
   more than one site.
3. Add login rate limiting and an audit log. Consider MFA for staff accounts.
4. Replace tuple `SelectField` choices before upgrading WTForms.
5. Raise the CI gates gradually: pylint score in CI, and a real mutation-testing
   run (mutmut) on the service modules.
