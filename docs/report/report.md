---
title: "Re-engineering a Legacy Flask Hospital Management System"
subtitle: "SFT7303 Software Development Management and Reengineering — Technical Report"
author: "Nikita Stepanenko, group \\<GROUP\\>"
date: "December 2026"
lang: en-GB
toc: true
toc-depth: 2
numbersections: true
geometry: margin=2.2cm
fontsize: 10pt
colorlinks: true
---

# Evidence policy {-}

Every measured number in this report can be reproduced. Each one is in a file under
`docs/evidence/` together with the command that produced it, or it comes from a CI
run linked there. Planning figures (estimates, weights, decision scores, risk scores)
are decisions, not measurements; they come from `docs/governance.md` and
`docs/modernization.md`. A test (`tests/test_report_numbers.py`) fails if the report
contains a number that appears in none of these sources. Repository:
<https://github.com/Joopenzie/hms>; release v2.0.0.

# Business problem, stakeholders, objectives

## The system and the problem

The Hospital Management System (HMS) is a Flask web application written in 2020 by
a team of students for the TCS Xplore case study (`ayushgd/hms`, MIT licence). A
hospital's registration desk registers, updates and discharges patients and
produces the bill. The pharmacy issues medicines and the diagnostics staff record
tests. The system stores personal and medical data.

Measured in Phase 1 (`docs/evidence/baseline/`), the 2020 code could not be
operated safely or changed cheaply:

| Problem | Business impact | Finding |
|---|---|---|
| Passwords stored and compared in plaintext; the role is the last character of the login | A database leak exposes every account; a login ending in `A` gets registration-desk rights | F5, F6 |
| The selected patient and the medicine/test carts are module globals (17 `global` declarations) | Two staff members working at once see or overwrite each other's patient: effectively single-user | F4 |
| 2020 stack: runs only on Python 3.8 (end of life); 20 known vulnerabilities in 5 of 12 packages | No security fixes possible; any platform update breaks it | F12, F13 |
| No tests, no CI; one 429-SLOC file holds all logic and changed in 79 of 195 commits | Every change is a manual regression risk | F1, F14 |
| Secret keys, demo credentials and the database committed to git | Credentials are public; patient data is versioned | F8, F10 |

Problem statement: the HMS holds sensitive data and has flaws that a multi-user
deployment would expose immediately. The hospital needs it safe for concurrent use
and maintainable, without a costly rewrite and without retraining staff.

## Stakeholders

| Stakeholder | Interest | Influence | Strategy |
|---|---|---|---|
| Hospital director (sponsor) | data-protection liability, continuity | high | manage closely: scope, go-live, risks, metrics |
| Course examiner | assessment | high | manage closely: evidence-based report |
| Registration desk, pharmacy, diagnostics staff | daily use, correct bills | low | keep informed; the UI must not change, their flows are pinned by tests |
| Patients (indirect) | privacy | low | represented by the security objectives |
| IT support | deployment, backup, rollback | medium | keep satisfied: Docker, `init-db`, rollback runbook |
| Original authors | attribution | low | monitor: credits and licence kept |

## Objectives and success criteria

Five SMART objectives, each with measurable success criteria fixed in Phase 2
(`governance.md` section 3) before any code was changed:

| Objective | Success criteria (target) |
|---|---|
| O1 remove critical security flaws | SC1 no plaintext password, no secret literal; SC2 bandit High/Medium 0/0; SC3 0 known vulnerabilities |
| O2 safe for concurrent users | SC4 two-client isolation test passes; SC5 explicit role enforced per route |
| O3 no regressions | SC6 all characterisation tests green |
| O4 cheap and safe to change | SC7 coverage at least 70 %; SC8 no function with CC above 10; SC9 pylint at least 8.0; SC10 largest module below 200 SLOC |
| O5 runnable and deliverable | SC11 Python 3.12 with CI green; SC12 one-command start and a rehearsed rollback |

Section 6 reports the result for each criterion.

# Current-state architecture and technical debt

## Repository analysis

The baseline was measured on the untouched upstream code (tag
`v0-legacy-baseline`) with `scripts/metrics.sh`. The same script, with the same
pinned tools, produced the after-snapshot. The legacy package had 5 modules
(648 SLOC):

- `Routes.py` held all 18 view functions (19 URL rules), the business rules, the
  SQL access and the module-global state.
- `Forms.py` held the forms and validators. Two forms queried the database in
  their class bodies, so the package could not be imported without a populated
  database (F16).
- `Models.py`, `Config.py`, `__init__.py` formed an import cycle (F15).

The diagrams in `docs/evidence/baseline/` (module dependencies, classes, physical
and logical ER model) were generated from the code and the shipped database. The ER
analysis showed that the shipped database declares no foreign keys, so deleting a
patient leaves orphaned medicine and test rows (F17).

## Technical debt and hotspots

| Metric (baseline) | Value |
|---|---|
| Largest module | `Routes.py`, 429 SLOC, maintainability index 31.93 |
| Functions with cyclomatic complexity above 10 | 3: `billing` 13, `update_result` 12, `pass_val.__call__` 11 |
| pylint (default / Flask-SQLAlchemy members ignored) | 0.00 / 5.34 |
| bandit | 1 High (B201, Flask debugger) |
| Hotspot score (churn × total CC) | `Routes.py` 8137, next `Forms.py` 1230 |
| Tests / coverage | 0 / 0 % |

The 21 findings (F1–F21 in `FINDINGS.md`) were each checked against the code. The
project brief's preliminary list was used as a hypothesis, not as fact: 10 findings
were confirmed, 5 refined, 1 rejected, and 5 were new.

For example, the brief quoted pylint at about 4.95; the measurement gave 0.00 with
the default configuration. 70 of its 81 errors were Flask-SQLAlchemy false
positives (F3). The negative-stock bug (F19) turned out to be prevented by a
validator; only a check-then-write race remains.

# Governance

## SDLC model

Constraints: a 24-hour window, one developer working with an AI assistant, legacy
code without tests, and assessment by evidence. Four models were scored against
these constraints (`governance.md` section 4):

| Model | Weighted score |
|---|---|
| Waterfall | 3.35 |
| Scrum | 2.65 |
| Kanban | 3.45 |
| **Hybrid: predictive phase gates + Kanban** | **4.65** |

The chosen hybrid has an outer layer of eight phases with fixed gates. The most
important gate: no refactoring before the characterisation tests are merged. The
inner layer is a Kanban board (GitHub Project, WIP limit 1). Scrum was rejected
because its roles and ceremonies collapse into one person and add overhead
without feedback.

## Scope, backlog and estimation

The backlog had 19 GitHub issues with labels, acceptance criteria, dependencies,
MoSCoW priority, story points (single-expert, modified Fibonacci) and PERT
three-point estimates. In total: 68 story points and 27.08 h PERT expected
(σ 1.23 h). The capacity check showed that everything would not fit. The 12 Must
items (18.54 h) plus two Should items made up the committed plan (21.67 h). The
rest was a stretch list in a fixed order.

The success criteria that depended on stretch items were declared "at risk" up
front.

Out of scope: a rewrite, microservices, new features, UI changes, MFA, an audit
log, schema migration tooling, PostgreSQL.

## Risk register

Ten risks were scored by probability × impact (`governance.md` section 8). The top
four and how they played out:

| Risk | Score | Response | Outcome |
|---|---|---|---|
| R1 refactoring breaks behaviour unnoticed | 20 | characterisation tests first, small PRs, CI | no regression reached `master`; the mutation smoke test caught 6 of 6 injected bugs throughout |
| R2 time runs out | 16 | MoSCoW, WIP 1, stretch order | all committed and all stretch items delivered |
| R10 AI output wrong or numbers invented | 15 | every number traced to evidence, self-review of every PR | two wrong statements were found and corrected openly (section 5.6) |
| R3 framework upgrade breaks APIs | 12 | one dependency group per step behind green tests | every breaking change met was fixed in its step and logged in `migration_log.md` |

## Change control

The process was enforced by GitHub, not left as a policy:

- **Branches and PRs.** Every change started from an issue, went on a branch and
  through a pull request. Merges are merge commits, so the small commits stay
  visible in the history.
- **Commits** follow Conventional Commits and reference their issue.
- **`master` is protected.** A pull request and the `test` and `security` checks
  are required; force-push and deletion are blocked.

Result over the whole project (`git_workflow_21.txt`): 110 non-merge commits, all of
them with a Conventional Commits type and an issue reference, in 21 merged pull
requests.

Compared with the 2020 process (reconstructed from the authors' backlog,
burndown and retrospective files in `docs/`):

| Aspect | 2020 | This project |
|---|---|---|
| Model | one Scrum sprint for five people | phase gates + Kanban |
| Definition of Done | claimed "unit testing is done"; the repository had 0 tests | the same items are enforced by CI on every PR |
| Merging | direct commits to master; the retrospective reports merge conflicts | protected `master`, PR flow |

# Modernization strategy

## Alternatives and decision

Four options were compared with a weighted matrix (`modernization.md` section 3).
Seven technical and business criteria were weighted from the objectives. Three
knock-out constraints applied: a supported Python (K1), vulnerabilities fixable to
0 (K2), and unchanged workflows and URLs (K3).

| Option | Weighted score | Knock-out |
|---|---|---|
| A1 keep as-is + security patches | 3.50 | fails K1, K2 |
| **A2 incremental refactoring to a modular monolith** | **4.10** | passes |
| A3 rewrite from scratch | 2.45 | K3 at risk |
| A4 extract microservices | 2.05 | K3 at risk |

A sensitivity analysis showed that A1 overtakes A2 only if cost and time together
carry more than about half of the weight. Even then A1 fails the knock-out
constraints. A3 would discard validated behaviour (18 views, validation and billing
rules) whose only specification is the code. A4 adds distribution to a 648-SLOC
system whose problems are inside the code, not in its scaling.

## Strategy: strangler within the monolith

The order of work was chosen so that risk drops early, and so that whatever is
merged still works if the window closes:

1. Safety net: characterisation tests, with known bugs as strict `xfail`.
2. Fix the dangerous defects in place: shared state, secrets, committed data,
   password hashing, roles.
3. Restructure: app factory and one blueprint per business area, with URLs kept.
4. Reduce complexity with a service layer.
5. Upgrade the stack one dependency group at a time.
6. Make CI a merge condition from step 2 onwards.

## Target architecture

`create_app()` builds the application from an environment-based configuration and
registers the extensions (database, CSRF) and six blueprints: `auth`, `patients`,
`pharmacy`, `diagnostics`, `billing`, `ops` (health check). Dependencies point
downwards only: views → services → models → extensions. Nothing imports a global
app object, which removes the import cycles. Per-user workflow state lives in the
signed session instead of module variables. Templates and URLs are the originals;
only the endpoint names in `url_for` gained a blueprint prefix.

# Implementation, testing and DevOps

## Safety net first

Before any change, 114 characterisation tests were written against the unchanged
legacy code (Python 3.8): 106 passed and 8 known bugs were marked as strict
`xfail`. Line and branch coverage of the legacy code was 93 %
(`tests/legacy_characterisation.txt`). The tests assert status codes, redirects,
flash messages and the database state after each action.

Strict `xfail` means that a known bug which unexpectedly passes fails the run.
Every fix therefore had to remove its marker in the same PR. A mutation smoke test
(6 deliberately injected bugs, such as "stock not decremented" or "password not
checked") showed that the suite catches all 6 on the legacy code. It runs in CI on
every PR and reports an injection whose pattern no longer matches as SKIPPED, so a
refactoring cannot silently disable it.

## Security and concurrency (O1, O2)

| Issue | Change | Proof |
|---|---|---|
| #10 shared state (F4) | `pid`, carts → session | the two-client tests (desk, pharmacy, diagnostics) flipped from `xfail` to pass |
| #7 secrets, debug (F7–F9) | configuration profiles; production refuses to start without `SECRET_KEY` or with the debugger on | bandit: 0 issues |
| #8 committed data (F10) | database and credentials removed from the tree; `flask init-db`, `flask seed-demo` | fresh-clone check in CI |
| #11 plaintext passwords (F6) | werkzeug salted hashes; existing passwords migrated | red/green test runs |
| #12 role from login suffix (F5) | `role` column, `@role_required` on every view; `flask upgrade-db` maps old suffixes, after a backup | every protected view declares its roles and is tested per role |
| #34 CSRF (new finding) | CSRF protection on every POST; two data-changing GET routes made POST-only | red/green test runs |

Finding #34 was not in the plan. It came up during #9, while the templates were
being restructured: five hand-written forms had no CSRF token, and two routes changed
data on a GET request. It was filed as a new issue and fixed with a test first.

## Structure and complexity

- **#9:** the app factory and blueprints replaced the god file. Import cycles:
  4 → 0.
- **#13:** fixed 5 paths that returned HTTP 500. Two of them were not in the
  findings and were found while writing the tests: confirming a medicine or a test
  cart with no patient selected.
- **#14:** extracted a billing service and a patient-update service, and split
  four more functions. Result: no function above CC 10.
- **#14 also fixed a display bug** that no test had pinned: for short stays the
  bill printed `0:00:00` or `1 day, 0:00:00` instead of a number of days. The
  page test was written against the legacy view first and failed there
  (`structure/billing_service_14.txt`).

## Dependency upgrade (#15)

The stack was upgraded in six steps:

1. Flask core
2. forms
3. a SQLAlchemy 1.4 bridge with 2.0 warnings turned into errors
4. Flask 3 and SQLAlchemy 2
5. runtime tools
6. CI

The full suite ran after each step (`docs/migration_log.md`, `evidence/upgrade/`).
Every breaking change that came up was fixed in its own step. One of them was
found only by diffing the rendered HTML of every form field, not by the tests:
WTForms 3 renders integer fields as `type="number"`. Result: Python 3.12, 0 known vulnerabilities, and
pip-audit made a blocking CI check.

## CI/CD and delivery

**CI** (`.github/workflows/ci.yml`, on every push and PR) has four jobs:

- **test:** ruff, tests with a 90 % coverage gate, mutation smoke, fresh-clone check;
- **security:** bandit and pip-audit, both blocking;
- **metrics:** radon, plus a gate that fails on any function with CC above 10;
- **image:** builds the Docker image and checks health, the non-root user, a login
  over HTTP and a restart.

**Docker** (#17): a 229 MB image, gunicorn as a non-root user, the database on a
volume, a `/healthz` endpoint and a health check.

**Release** (#19): a tag `vX.Y.Z` re-runs the tests and publishes a GitHub Release
with notes from `CHANGELOG.md`. The release is v2.0.0, not v1.0.0 as planned: the
upstream authors' tags `v1.0.0` and `v1.0.1` already existed in the fork, and the
release breaks operation (Python, `SECRET_KEY`, database upgrade), which SemVer
treats as a major version.

## Corrections made in the open

Two statements made by the project were wrong. Both were corrected in the open, not
silently:

1. **Python version in F12.** Finding F12 said the 2020 stack fails on Python 3.12.
   Measured during #15, it runs on 3.12 with about 68 000 deprecation warnings and
   fails on 3.14. FINDINGS, the strategy and the defence notes were corrected.
2. **Baseline bandit severity.** An annotation in the #7 evidence called the
   baseline bandit finding "Low"; the tool output says HIGH. The annotation was
   corrected in #20.

# Evaluation

## Before and after

Both snapshots were made with `scripts/metrics.sh` and the same tool versions
(details and every source file: `docs/evaluation.md`).

| Metric | Before | After |
|---|---|---|
| Largest module (SLOC) | 429 | 158 |
| Average CC (functions) | 3.66 | 2.94 |
| Max CC / functions above 10 | 13 / 3 | 9 / 0 |
| Lowest maintainability index | 31.93 | 51.61 |
| pylint (adjusted) | 5.34 | 8.09 |
| bandit High / Medium / Low | 1 / 0 / 0 | 0 / 0 / 0 |
| Known vulnerabilities | 20 | 0 |
| Tests / line coverage | 0 / 0 % | 239 / 96.9 % |
| CI | none | 4 jobs, 126 s on `master` |

The code grew from 648 to 940 SLOC. The new code is configuration, CLI commands,
role checks, services, health checks and CSRF handling, none of which existed
before; the largest module shrank to 158 SLOC.

## Success criteria

All twelve criteria are met (SC1–SC12, with sources in `evaluation.md` section 3).
Two of them only on the second evaluation run. The first after-run on v2.0.0 is kept
unchanged in `evidence/after_run1/`:

- **SC2.** bandit reported one Medium finding: a column name formatted into SQL in
  `upgrade-db`. It was replaced by two fixed statements.
- **SC9.** pylint gave 7.66. Behind it was a real defect: the four custom
  validators inherited from `FlaskForm` without being forms, and three of them
  dropped their default message. A test failed 7 times on the old code before the
  fix. Score afterwards: 8.09.

Style-only messages were deliberately left: changing them would raise the number,
not the quality.

## Security

| Before | After |
|---|---|
| Plaintext passwords compared in SQL | Salted hashes |
| Role by login suffix | Explicit role checked per route |
| Secrets in code and history | Secrets from the environment; production refuses unsafe settings |
| Debugger reachable | No debugger in production |
| No CSRF on three forms | CSRF on every POST |
| 20 known vulnerabilities | 0 |

The keys that remain in git history (F8) are treated as compromised and are no
longer used. History was not rewritten, because the brief forbids it on `master`.

## Migration and rollback

`flask upgrade-db` migrates a 2020 database in one transaction, after an automatic
backup, and is idempotent. Password hashes cannot be reversed. A rollback across the
migration is therefore a restore of the backup, never a down-migration
(`docs/rollback.md`).

The rollback was rehearsed with `scripts/rollback_drill.sh`
(`evidence/rollback_drill.txt`):

1. The 2020 code cannot log in on an upgraded database. This is why rolling back
   the code alone is not enough.
2. After the backup is restored, the checksum equals the original and the 2020 code
   works again.
3. A container rolled back from a candidate image to `hms:v2.0.0` on the same volume
   is healthy and keeps its data and logins.

## Process: estimates against actuals

For the closed issues, the PERT estimates totalled 23.02 h and the recorded time
2.66 h, a ratio of 0.12 (`governance/estimates_vs_actuals.txt`). The recorded time
is AI-pair wall time between pull requests. It excludes review and waiting for merge
approval, so it is a lower bound. The estimates assumed a student working alone; the
gap shows they were calibrated for the wrong way of working.

For a future AI-assisted project, these recorded actuals are a better basis for
estimation than expert judgement.

# Conclusions, limitations, recommendations

**Conclusions.** The HMS was made safe for concurrent multi-user operation and
maintainable without a rewrite and without visible change to its users. All five
objectives and twelve success criteria are met, and each claim is backed by a
reproducible measurement.

Three practices did most of the work:

- characterisation tests before any change, including tests that pin known bugs;
- small, test-guarded steps merged through CI;
- measuring with the same script before and after.

**Limitations.**

- SQLite is not suitable for many concurrent writers.
- There is no schema migration tool beyond the one-off `upgrade-db`.
- There is no MFA, no login rate limiting and no audit trail.
- Tests use Flask's test client, not a browser.
- The mutation test covers 6 hand-written mutations.
- The legacy class names and message texts were kept on purpose, because the tests
  pin the behaviour. They account for most of the remaining pylint messages.
- A bug found during the evaluation (the default admission date was computed
  when the module was imported) was fixed after it, in #44, test first. The
  evaluation metrics were measured before that fix.

**Recommendations.**

1. Introduce Flask-Migrate before the next schema change, and PostgreSQL for more
   than one site.
2. Add login rate limiting and an audit log; consider MFA for staff.
3. Replace tuple `SelectField` choices before WTForms 3.4.
4. Add a pylint gate and a real mutation-testing run on the service modules.

# References {-}

- Upstream project: ayushgd/hms, <https://github.com/ayushgd/hms> (MIT licence).
- This project: <https://github.com/Joopenzie/hms>; release v2.0.0; CI runs linked
  in `docs/evidence/ci/`.
- M. Feathers, *Working Effectively with Legacy Code*, Prentice Hall, 2004
  (characterisation tests).
- M. Fowler, "StranglerFigApplication", martinfowler.com, 2004.
- M. Fowler, *Refactoring*, 2nd ed., Addison-Wesley, 2018.
- T. J. McCabe, "A Complexity Measure", *IEEE Transactions on Software Engineering*,
  SE-2(4), 1976.
- Keep a Changelog 1.1.0, <https://keepachangelog.com>; Semantic Versioning 2.0.0,
  <https://semver.org>; Conventional Commits 1.0.0,
  <https://www.conventionalcommits.org>.
- Tools: radon, pylint, bandit, pip-audit, pytest, coverage.py, ruff, GitHub
  Actions, Docker, pandoc.

# AI usage statement {-}

**Tools.** Claude Code (Anthropic, Claude Opus 5.5 model) running in VS Code, used
as a pair programmer through the whole project.

**What the AI did.** It took part in every phase:

- ran the measurement tools and drafted the findings, governance and strategy
  documents from those measurements;
- wrote tests, application changes, scripts, CI workflows and this report;
- opened the pull requests and updated the project board.

Commits that it co-authored carry a `Co-Authored-By` trailer.

**What I did and how the results were checked.**

- **Scope and decisions.** I wrote the brief: its phases, rules and priorities.
  Every pull request was merged only after my explicit approval in the session, and
  `master` accepts changes only through pull requests with green CI.
- **Mechanical checks of AI output.** The brief's rules were enforced mechanically
  where possible, so that checking does not depend on trusting the assistant:
  - no number without a source: tests check this for `evaluation.md` and this report;
  - red-before-green test runs saved as evidence for each fix;
  - a mutation smoke test to show that the tests can fail;
  - CI gates on every pull request.
- **Defence preparation.** After each phase, questions an examiner is likely to ask,
  with answers, were added to `docs/DEFENSE_NOTES.md` (in Russian) for me to study,
  so that I can explain each decision myself.
- **Errors found in AI output.** They were corrected in the open and are visible in
  the history:
  - the F12 Python version;
  - the bandit severity annotation;
  - a changelog line that misdescribed finding F5, fixed before commit;
  - a misplaced commit in #11, disclosed in its PR;
  - several inaccurate counts in the first draft of this report, found by checking
    them against the evidence files.

<!-- Student: describe here in your own words how you reviewed the work
(which PRs you read, what you re-ran yourself). -->

**Limits.** The recorded hours are AI-pair wall time and say nothing about how long
the same work would take without the assistant.
