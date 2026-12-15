# Project governance: HMS re-engineering

Course: SFT7303 Software Development Management and Reengineering.
Scope: re-engineering of the legacy Flask *Hospital Management System*
(upstream [`ayushgd/hms`](https://github.com/ayushgd/hms), MIT) within a 24-hour window
by a single developer. Measured facts about the legacy system:
[`docs/evidence/baseline/FINDINGS.md`](evidence/baseline/FINDINGS.md) (referenced below as F1…F21).

---

## 1. Business problem

The HMS is used by a hospital's registration desk, pharmacy and diagnostics staff to
register patients, record medicines and tests, and produce the discharge bill. It stores
personal and medical data. In its current state it cannot be operated safely or changed
cheaply:

| Problem | Business impact | Evidence |
|---|---|---|
| Passwords stored and compared in plaintext; role derived from the last character of the login | Any database leak exposes every account; anyone who can create a login ending in `A` gets registration-desk rights | F5, F6 |
| Module-level shared state for the "current patient" and carts | With two staff members working at once, one can see or overwrite another's patient data. The system is effectively single-user | F4 |
| Stack from 2020; does not start on a supported Python; 20 known vulnerabilities | Cannot receive security fixes; any OS or Python update breaks it | F12, F13 |
| No tests, no CI, a 429-SLOC god file that changed in 79 of 195 commits | Every change is a manual-regression risk; changes are slow and expensive | F1, F14 |
| Secrets, demo credentials and the database committed to git | Credentials are public; patient data versioned in source control | F8, F10 |

**Problem statement.** The HMS holds sensitive patient data but has security flaws that
a multi-user deployment would expose immediately. It cannot be upgraded or changed
without a high risk of regressions. The hospital needs it to become safe for
concurrent use and maintainable, *without* a costly rewrite or retraining of staff.

## 2. Stakeholders

| Stakeholder | Role in the system | Interest | Influence | Strategy |
|---|---|---|---|---|
| Hospital director / owner (sponsor) | Pays for and owns the system | High: data-protection liability, continuity | High | **Manage closely**: approves scope and go-live; sees the risk register and before/after metrics |
| Course instructor / examiner | Assesses this project | High | High | **Manage closely**: evidence-based report, defense |
| Registration desk executives (role A) | Create, update and discharge patients; billing | High: daily users, bill correctness | Low | **Keep informed / involve**: UI must not change; acceptance through characterisation tests of their flows |
| Pharmacist (role P) | Issues medicines, stock | High | Low | **Keep informed**: medicine issue flow unchanged |
| Diagnostic executive (role D) | Records diagnostic tests | High | Low | **Keep informed**: diagnostics flow unchanged |
| Patients (indirect) | Their data is stored | High (privacy) | Low (no direct voice) | **Represented by** the security objectives (O1, O2) |
| IT support / operations | Deploys, backs up, restores | Medium: easy deployment and rollback | Medium | **Keep satisfied**: Docker, `init-db`, backup and rollback runbook |
| Developer (student, N. Stepanenko) | Re-engineers the system | High | High (technical decisions) | Owns backlog, risks, change control |
| Original authors (upstream) | Created the code, MIT licence | Low | Low | **Monitor**: attribution kept in README and LICENSE |

```mermaid
quadrantChart
    title Stakeholder power / interest grid
    x-axis Low interest --> High interest
    y-axis Low influence --> High influence
    quadrant-1 Manage closely
    quadrant-2 Keep satisfied
    quadrant-3 Monitor
    quadrant-4 Keep informed
    Director / sponsor: [0.85, 0.9]
    Examiner: [0.9, 0.82]
    Developer: [0.8, 0.7]
    IT support: [0.5, 0.58]
    Registration desk: [0.85, 0.3]
    Pharmacist: [0.75, 0.22]
    Diagnostics: [0.7, 0.16]
    Patients: [0.62, 0.08]
    Upstream authors: [0.15, 0.12]
```

### Communication plan

| Audience | What | When | Channel |
|---|---|---|---|
| Sponsor, examiner | Scope, risks, before/after metrics, release | Phase gates; final report | `governance.md`, `evaluation.md`, report, presentation |
| End users (A, P, D) | "Nothing changes in the UI; passwords are reset" notice; demo accounts | Before go-live | README, release notes |
| IT support | How to deploy, back up, restore, roll back | Release | `README.md`, `docs/rollback.md`, `docker-compose.yml` |
| Developer (self) | Work status, decisions | Continuously | GitHub Project board, issues, PRs, `DEFENSE_NOTES.md` |

## 3. Objectives and success criteria

SMART objectives for this 24-hour engagement (time-bound: by the end of the window,
2026-12-16 15:00 +05). Baselines are measured values from
[`SUMMARY.md`](evidence/baseline/SUMMARY.md); targets are verified in Phase 7 with the
same script (`scripts/metrics.sh`).

| # | Objective | Success criterion (measurable) | Baseline | Target |
|---|---|---|---|---|
| O1 | Remove critical security flaws | SC1: no plaintext password stored or compared; no secret literal in the tree | plaintext (F6); 2 literals (F7, F8) | 0 |
| | | SC2: bandit High / Medium findings | 1 / 0 | 0 / 0 |
| | | SC3: known vulnerabilities (pip-audit) | 20 | 0 |
| O2 | Make the system safe for concurrent users | SC4: two-client isolation test passes | fails (F4) | passes |
| | | SC5: role from an explicit field, enforced per route | login suffix (F5) | tested per route |
| O3 | Preserve existing behaviour (no regressions) | SC6: all characterisation tests green on the final code | — (no tests) | 100% green |
| O4 | Make change cheap and safe | SC7: line coverage | 0% | ≥ 70% |
| | | SC8: functions with CC > 10 | 3 | 0 |
| | | SC9: pylint score (Flask-SQLAlchemy adjusted; default also reported) | 5.34 (0.00) | ≥ 8.0 |
| | | SC10: largest module SLOC | 429 | < 200 |
| O5 | Make it runnable and deliverable on a supported platform | SC11: runs on a supported Python with CI green on `master` | Python 3.8 only (EOL), no CI | Python 3.12, CI green |
| | | SC12: one-command start (`docker compose up`) and documented rollback, rehearsed | none | done, log in `docs/evidence/` |

If a criterion is not met at the end, the report says so and explains why. It is not
re-worded.

## 4. SDLC model

### Comparison

Project constraints: **24-hour hard deadline**, **one developer** (with an AI assistant),
**legacy code without tests** (high regression risk), deliverables must be **evidence-based**
(course assessment), and requirements are fixed by the brief while the technical
understanding grows as work proceeds.

Scores 1 (poor) to 5 (good). Weights reflect the constraints above.

| Criterion | Weight | Predictive (Waterfall) | Scrum | Kanban | Hybrid (phase plan + Kanban) |
|---|---|---|---|---|---|
| Fits a fixed 24 h deadline with fixed deliverables | 0.25 | 4 | 2 (sprints of hours are artificial) | 3 | 5 |
| Controls regression risk (quality gates: "no refactoring before tests") | 0.25 | 4 (stage gates) | 3 | 2 (no built-in gates) | 5 |
| Overhead for a single developer | 0.20 | 3 (heavy upfront docs) | 1 (roles and ceremonies for one person) | 5 | 4 |
| Adapts to findings during the work | 0.15 | 1 | 4 | 5 | 4 |
| Produces traceable evidence (plan vs actual, flow) | 0.15 | 4 | 4 | 3 | 5 |
| **Weighted score** | 1.00 | **3.35** | **2.65** | **3.45** | **4.65** |

### Decision: hybrid

- **Predictive outer layer**: eight phases with gates fixed in advance (baseline → governance →
  strategy → tests → implementation → DevOps → evaluation → documents). A gate is not
  crossed until its exit criterion holds. The most important gate: **no refactoring PR
  before the characterisation tests (#5) are merged**.
- **Kanban inner layer**: backlog items flow through `Backlog → In progress → Review → Done`
  on the [GitHub Project](#7-tooling) with **WIP limit 1 in progress**. A single developer
  gains nothing from parallel work in progress, and the 2020 retrospective names
  duplicated and colliding work as a problem.
- **Not Scrum**: with one person, the Scrum roles collapse into one, and a one-day sprint
  carries ceremony overhead with no feedback benefit.

## 5. Scope and backlog

### Scope

**In scope:** the security, concurrency, testability, dependency and delivery problems
listed in §1. The user interface and URLs stay as they are.

**Out of scope (Won't have, this release):** rewrite in another framework,
microservices, new features, UI redesign, MFA, audit log of user actions, schema
migration tooling (Alembic), foreign-key constraints for the implicit `patient_id`
relations (F17), production database (PostgreSQL). These are listed as
recommendations in the report.

### Estimation method

- **Story points**, modified Fibonacci (1, 2, 3, 5, 8), relative effort and uncertainty.
  Planning poker needs a team, so these are **single-expert estimates**. They are
  cross-checked with:
- **PERT three-point estimates** in hours: optimistic O, most likely M, pessimistic P;
  expected E = (O + 4M + P) / 6, standard deviation σ = (P − O) / 6. The project total
  assumes independent items: σ_total = √Σσ².
- **Prioritisation: MoSCoW.** Must = needed to meet O1–O3 or a course deliverable.
  Should = important, but the system is safe without it. Could = nice to have.
  Won't = see scope.
- Actual hours are recorded when each issue is closed, so estimate accuracy can be
  evaluated in Phase 7.

For comparison: in the 2020 product backlog the nine user stories carry "story points"
1, 2, …, 9, each value used exactly once. That is a ranking, not a size estimate.

### Backlog

Issue #1 (Phase 1 baseline, Must, done) is not repeated below.

| # | Item | Labels | MoSCoW | SP | O | M | P | PERT E (h) | σ (h) | Phase | Depends on |
|---|---|---|---|---|---|---|---|---|---|---|---|
| #3 | Governance: SDLC choice, stakeholders, objectives, backlog, schedule, risks | docs | Must | 3 | 1.5 | 2 | 3 | 2.08 | 0.25 | 2 | — |
| #4 | Modernization strategy: weighted comparison of alternatives and target architecture | docs | Must | 2 | 0.5 | 1 | 1.5 | 1.00 | 0.17 | 3 | #3 |
| #5 | Characterisation test safety net for the legacy behaviour | test | Must | 5 | 2 | 3 | 5 | 3.17 | 0.50 | 4 | #6 |
| #6 | Reproducible environment: UTF-8 requirements, dev/runtime split, .gitignore | tech-debt | Must | 1 | 0.25 | 0.5 | 1 | 0.54 | 0.12 | 4 | — |
| #7 | Configuration and secrets from environment, debug off by default | security | Must | 2 | 0.5 | 0.75 | 1.5 | 0.83 | 0.17 | 5 | #5 |
| #8 | Remove database and credential files from the working tree; add init-db and seed-demo commands | security | Must | 3 | 0.5 | 1 | 2 | 1.08 | 0.25 | 5 | #7 |
| #9 | App factory and blueprints; remove cyclic imports | tech-debt | Should | 8 | 1.5 | 2.5 | 4 | 2.58 | 0.42 | 5 | #5, #7 |
| #10 | Eliminate module-level shared state (pid, issue_med, add_test) | security, tech-debt | Must | 5 | 1 | 1.5 | 3 | 1.67 | 0.33 | 5 | #5 |
| #11 | Hash passwords and migrate existing users | security | Must | 5 | 0.75 | 1.25 | 2.5 | 1.38 | 0.29 | 5 | #8 |
| #12 | Explicit role field and @role_required decorator | security | Must | 3 | 0.5 | 1 | 2 | 1.08 | 0.25 | 5 | #11 |
| #13 | Fix crash paths found in the baseline (billing unknown bed type, empty cart submit) | tech-debt | Should | 2 | 0.25 | 0.5 | 1 | 0.54 | 0.12 | 5 | #5 |
| #14 | Reduce complexity of billing and update_result; extract service layer | tech-debt | Should | 3 | 0.5 | 1 | 2 | 1.08 | 0.25 | 5 | #9 |
| #15 | Upgrade to Flask 3.x, Flask-SQLAlchemy 3.x, SQLAlchemy 2.x, current WTForms | tech-debt, security | Should | 8 | 1 | 2 | 4 | 2.17 | 0.50 | 5 | #9 |
| #16 | Code style: ruff, snake_case module names | tech-debt | Could | 2 | 0.25 | 0.5 | 1 | 0.54 | 0.12 | 5 | #9 |
| #17 | Dockerfile and docker-compose with healthcheck | ci | Should | 3 | 0.5 | 1 | 2 | 1.08 | 0.25 | 6 | #7, #8 |
| #18 | GitHub Actions CI: lint, tests with coverage gate, bandit, pip-audit, radon, Docker build | ci | Must | 3 | 0.75 | 1 | 2 | 1.12 | 0.21 | 6 | #5 |
| #19 | Release workflow and CHANGELOG (v1.0.0) | ci, docs | Could | 2 | 0.25 | 0.5 | 1 | 0.54 | 0.12 | 6 | #18 |
| #20 | Evaluation: after-metrics, before/after table, rollback plan and rehearsal | docs | Must | 3 | 1 | 1.5 | 2.5 | 1.58 | 0.25 | 7 | #18 |
| #21 | Final documentation: README, technical report (PDF), presentation outline, demo script | docs | Must | 5 | 2 | 3 | 4 | 3.00 | 0.33 | 8 | #20 |
| | **Total (19 items)** | | | **68** | | | | **27.08** | **1.23** | | |

| MoSCoW | Items | SP | PERT E (h) |
|---|---|---|---|
| Must | 12 | 40 | 18.54 |
| Should | 5 | 24 | 7.46 |
| Could | 2 | 4 | 1.08 |

### Capacity check

Phase 1, including tool installation and forking, used ≈1.1 h of the 24 h window (15:00–16:05; the last Phase 1 commit is at 16:05), which leaves ≈22.9 h. The window start (15:00) is a planning assumption; actual hours per issue are recorded on the issues.

| Scope | PERT E | Fits in 22.9 h? |
|---|---|---|
| Must (12 items) | 18.54 h | yes |
| Must + #9 blueprints + #13 crash fixes (the **committed plan**) | 21.67 h | yes, with little margin (≈2.4 h buffer in the schedule, scheduled at the most-likely M values) |
| Everything (19 items) | 27.08 h (95% ≈ 29.1 h = E + 1.645σ) | **no** |

The overrun is resolved by priority, not by optimistic re-estimation:

- **Committed:** all Must items, plus #9 (blueprints, which unblocks the rest of the
  architecture work) and #13 (cheap, removes user-visible crashes).
- **Stretch, pulled in only if ahead of plan, in this order:** #15 dependency upgrade →
  #17 Docker → #14 service layer → #16 style → #19 release workflow.
- **Consequence, stated up front:** success criteria SC3 (0 known vulnerabilities) and
  SC11 (supported Python) depend on #15; SC8 (no CC > 10) and SC10 (largest module < 200
  SLOC) depend on #14 and #9; SC12 depends on #17. These criteria are **at risk** (R2).
  The order above puts the security-relevant upgrade first.
- Anything not delivered goes to *Limitations / Future work* in the report.

Pair work with an AI assistant may beat these estimates. The actual hours recorded in
each closed issue will show whether it did, and that comparison is part of the evaluation.

## 6. Schedule

Window: 2026-12-15 15:00 → 2026-12-16 15:00 (+05). Phase 1 is shown as actual time.
Durations are the most-likely (M) estimates. The committed plan ends at 12:35, which leaves a ≈2.4 h buffer.
Implementation order follows the brief's value order: tests → shared state → secrets →
hashing → CI → blueprints. CI (#18, Phase 6) is pulled forward into the implementation
phase, so every later PR is gated by it. Actual dates come from the PR merge timestamps.

```mermaid
gantt
    title HMS re-engineering, committed 24 h plan
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H:%M
    todayMarker off

    section 1 Baseline
    #1 Baseline metrics (actual)           :done, p1, 2026-12-15 15:00, 65m
    section 2 Governance
    #3 Governance, backlog, board          :active, p2, after p1, 120m
    section 3 Strategy
    #4 Modernization strategy              :p3, after p2, 60m
    section 4 Safety net
    #6 Reproducible environment            :p4a, after p3, 30m
    #5 Characterisation tests              :crit, p4b, after p4a, 180m
    section 5 Implementation
    #10 Remove shared state                :crit, p5a, after p4b, 90m
    #7 Config and secrets                  :p5b, after p5a, 45m
    #8 Remove DB and credentials, init-db  :p5c, after p5b, 60m
    #11 Password hashing                   :crit, p5d, after p5c, 75m
    #12 Role field, role_required          :p5e, after p5d, 60m
    #18 CI pipeline (pulled forward)       :crit, p5f, after p5e, 60m
    #9 App factory and blueprints          :p5g, after p5f, 150m
    #13 Crash path fixes                   :p5h, after p5g, 30m
    section 7 Evaluation
    #20 After-metrics, rollback drill      :p7, after p5h, 90m
    section 8 Documents
    #21 README, report, slides outline     :p8, after p7, 180m
    section Buffer
    Buffer, demo rehearsal                 :p9, after p8, 145m
    Deadline                               :milestone, m1, 2026-12-16 15:00, 0m
```

**Stretch items** (#15 → #17 → #14 → #16 → #19, 5.42 h PERT E in total) have no slot. They
are pulled in after #13 only if the actual time at that point is ahead of the plan; each one
pushes #20/#21 later and eats the buffer. The critical path (marked) is tests →
shared-state fix → hashing → CI, the items the brief ranks highest if time runs short.

## 7. Tooling

| Purpose | Tool |
|---|---|
| Backlog, Kanban board | [GitHub Issues](https://github.com/Joopenzie/hms/issues) + GitHub Project "HMS re-engineering" (Status: Backlog / In progress / Review / Done; fields: MoSCoW, Story points, PERT E, Phase) |
| Version control | Git, fork of the upstream with full history; tag `v0-legacy-baseline` |
| Quality gates | pytest + coverage, ruff, bandit, pip-audit, radon (GitHub Actions from #18) |
| Metrics | `scripts/metrics.sh` (same script before and after) |

## 8. Risk register

Probability (P) and impact (I) on a 1–5 scale; score = P × I. Owner for all: the
developer (sole team member). The sponsor is informed of risks scoring ≥ 12.

| ID | Risk | P | I | Score | Response (type: action) | Trigger / early warning |
|---|---|---|---|---|---|---|
| R1 | Refactoring breaks existing behaviour unnoticed | 4 | 5 | **20** | Mitigate: characterisation tests before any refactor (gate); small PRs; CI on every PR | A test needs its assertion changed to pass |
| R2 | Time runs out before Must items are done | 4 | 4 | **16** | Mitigate: MoSCoW order, WIP 1, 3 h buffer; cut Should/Could first; record cuts in report | Cumulative actual exceeds plan by > 1 h at a phase gate |
| R3 | Flask 3 / SQLAlchemy 2 upgrade breaks APIs (`query` legacy API, `wtforms.fields.html5`, Werkzeug changes) | 4 | 3 | **12** | Mitigate: upgrade one group at a time behind green tests; log in `migration_log.md`. Fallback: newest 2.x versions that fix the CVEs | Test failures after an upgrade step that are not fixed within 30 min |
| R4 | Data loss during password or role migration | 2 | 5 | 10 | Avoid / mitigate: automatic backup before migration; idempotent script; rehearsed restore. Hashes are irreversible, so rollback = restore the backup | Migration run without a fresh backup file |
| R5 | Secrets in git history are exploited (F8, F10) | 3 | 4 | **12** | Mitigate: treat as compromised, rotate (new `SECRET_KEY`, reset demo passwords). Do **not** rewrite shared history without agreement; `git filter-repo` documented as an option | Any secret literal found by bandit or grep in a PR |
| R6 | Characterisation tests pin down buggy behaviour (e.g. shared state) as "correct" | 3 | 3 | 9 | Mitigate: known bugs tested as strict `xfail` with a finding reference; flipped to pass when fixed | A test asserts a behaviour listed in FINDINGS as a bug |
| R7 | Legacy code is hard to test (DB queries at import time F16, globals F4) | 4 | 3 | **12** | Mitigate: test fixture creates the DB before importing the app; accept integration-level tests first, unit tests after the app factory exists | Tests cannot import the package |
| R8 | Environment drift between Windows dev, Python 3.8 baseline and Linux CI | 3 | 3 | 9 | Mitigate: pinned requirements, Docker image, CI on Linux as the reference; LF endings enforced (`.gitattributes`) | Passes locally, fails in CI |
| R9 | Behaviour change visible to users (URLs, forms, messages) | 2 | 4 | 8 | Avoid: keep URLs and templates; tests assert status codes, flash messages and redirects | Template or route diff in a refactoring PR |
| R10 | Over-reliance on AI output: wrong code or invented numbers in the report | 3 | 5 | **15** | Mitigate: every number traced to `docs/evidence/`; developer reviews every PR; defense notes after each phase; AI usage declared | A figure in the report without a source file |

## 9. Change control

- **Branches.** Every change starts from an issue on a branch `feature/<issue>-<slug>`
  (`fix/…` for bug fixes). Nobody pushes to `master` directly.
- **Commits.** [Conventional Commits](https://www.conventionalcommits.org/)
  (`feat:`, `fix:`, `refactor:`, `test:`, `ci:`, `docs:`, `chore:`), small and focused,
  each with `refs #<issue>` in the body.
- **Pull requests** close their issue (`Closes #n`) and describe how to verify the change.
  A PR is merged only when:
  1. CI is green (from #18; before that, the PR lists the local test run),
  2. the developer has reviewed the diff (single-developer project: self-review,
     recorded by the merge),
  3. the Definition of Done below holds.
- **Branch protection on `master`.** Pull request required, force-push and deletion
  blocked. After #18 the CI job is added as a required status check.
- **Merge strategy.** Merge commits (no squash), so the small commits stay visible in
  the history.
- **Releases.** Semantic versioning. `v0-legacy-baseline` is the untouched upstream;
  `v1.0.0` is the re-engineered release with a `CHANGELOG.md`.

### Definition of Done (to-be)

An item is done when: acceptance criteria in its issue are ticked; tests for the change
exist and pass in CI; coverage gate and bandit/pip-audit gates pass; no new function
with CC > 10; docs and `DEFENSE_NOTES.md` updated where relevant; PR merged and the
issue closed with actual hours.

## 10. As-is vs to-be process

The 2020 process is reconstructed from the authors' artefacts in `docs/`:
`Product Backlog_HMS.xls`, `Sample_Sprint Backlog & Burndown Chart (2).xlsx`,
`Sample_Retrospective Backlog.xlsx`, `DOD.pdf`, `python.xls`, `jira_screenshot_1.JPG`.

| Aspect | As-is (2020, original team) | To-be (this project) |
|---|---|---|
| Model | Scrum: one 6-day sprint, Scrum Master named, sprint goal "deliver an MVP" | Hybrid: phase gates + Kanban (WIP 1) |
| Team | 5 members (one of them has no commits in git history) | 1 developer + AI assistant (declared) |
| Backlog | 9 user stories in Excel; tasks in a sprint backlog; Jira board (screenshot) | 20 GitHub issues with labels, acceptance criteria and dependencies, linked to commits and PRs |
| Estimation | "Story points" 1–9, each used once (a ranking); task hours in a burndown (270 h) | Fibonacci SP (expert) + PERT hours with σ; actual hours recorded per issue |
| Prioritisation | "Business priority" rank 1–9 | MoSCoW with an explicit capacity check |
| Definition of Done | Per story, in a PDF; claims "unit testing is done" and "static code analysis done". The repository has 0 tests, and nothing verified the claims (F14) | Automated: CI enforces tests, coverage, bandit, pip-audit and complexity on every PR |
| Testing | Manual ("Testing the login page" tasks) | Automated characterisation and unit tests, coverage gate |
| Version control | Direct commits to master; the retrospective reports merge conflicts and duplicated work | Feature branches, PRs, protected `master`, Conventional Commits |
| Configuration and data | Secrets, DB and credentials committed | Secrets from environment; DB created by `init-db`; nothing sensitive tracked |
| Delivery | Manual (Google App Engine traces: `app.yaml`, `main.py` ignored in git) | Docker image, CI build, tagged release with changelog |
| Retrospective | "Improve our foundations on Git and Jira"; duplicated tasks | Addressed by WIP 1, one issue per branch, PR-based flow |
