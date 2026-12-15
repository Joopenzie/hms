# Modernization strategy

Inputs: measured state of the legacy system
([`evidence/baseline/FINDINGS.md`](evidence/baseline/FINDINGS.md), findings F1–F21),
objectives and success criteria SC1–SC12 and the backlog ([`governance.md`](governance.md)).

## 1. Constraints that every option must satisfy

| # | Constraint | Source |
|---|---|---|
| K1 | Runs on a supported Python (the 2020 stack crashes on Python ≥ 3.14 and only runs with deprecation warnings on 3.12–3.13; Python 3.8 is end-of-life) | F12, SC11 |
| K2 | Known dependency vulnerabilities can be brought to 0 | F13, SC3 |
| K3 | Existing users' workflows, screens and URLs keep working. The navigation bar hard-codes 10 URLs (`templates/layout.html`) and the templates reference 16 endpoints via `url_for` | SC6, R9 |
| K4 | Deliverable by one developer within the 24 h window | governance §5 |

K1–K3 are knock-out criteria: an option that cannot meet them is rejected whatever its
score. K4 is reflected in the cost and time criteria below.

## 2. Alternatives

| # | Option | What it means here |
|---|---|---|
| A1 | **Keep as-is + security patches** | Hash passwords, move the secret to the environment, turn debug off. Keep the structure and the 2020 stack |
| A2 | **Incremental refactoring to a modular monolith** | Characterisation tests first. Then a Flask app factory, blueprints per business area and a service layer, with shared state removed. Dependencies upgraded to Flask 3 / SQLAlchemy 2 in steps. Strangler approach inside the monolith: one area moved at a time behind green tests |
| A3 | **Rewrite from scratch** (e.g. FastAPI + a new front end) | New code base; the legacy app runs until the rewrite is complete |
| A4 | **Extract microservices** (e.g. billing, pharmacy) | Separate deployable services with their own APIs and data |

## 3. Weighted decision matrix

Scores 1 (worst) to 5 (best). For risk, cost and complexity a **higher score means less
risk / lower cost / simpler**. Weights express the objectives in `governance.md` §3:
security and safety first (O1, O2, O3), then maintainability (O4), then delivery (O5, K4).

| Criterion | Type | Weight | A1 Keep + patches | A2 Modular monolith | A3 Rewrite | A4 Microservices |
|---|---|---|---|---|---|---|
| T1 Security outcome: fixes F4–F9 and F13 | technical | 0.20 | 2 | 5 | 4 | 3 |
| T2 Maintainability gain: structure, testability, complexity | technical | 0.15 | 1 | 4 | 5 | 3 |
| T3 Regression risk (5 = lowest) | technical | 0.20 | 4 | 4 | 1 | 2 |
| T4 Operational simplicity (5 = simplest to run) | technical | 0.10 | 4 | 4 | 3 | 1 |
| B1 Cost / effort (5 = cheapest) | business | 0.15 | 5 | 3 | 1 | 1 |
| B2 Time to value within the window | business | 0.15 | 5 | 4 | 1 | 1 |
| B3 User disruption (5 = none) | business | 0.05 | 5 | 5 | 2 | 4 |
| **Weighted score** | | **1.00** | **3.50** | **4.10** | **2.45** | **2.05** |
| Knock-out K1–K3 | | | **fails K1, K2** | passes | passes K1, K2; K3 at risk | passes K1, K2; K3 at risk |

Rationale for the scores:

- **A1** is cheapest and fastest, and small patches carry little regression risk. But it
  leaves the global state (F4), the role-by-suffix logic (F5), the god file (F1) and the
  dead stack in place. Upgrading Flask is not a "patch". On Flask 1.1.2 / Werkzeug 1.0.1
  the app cannot run on a supported Python and keeps 20 known vulnerabilities. **Rejected
  by K1/K2** regardless of score.
- **A2** removes every listed defect and keeps all validated behaviour, because each step
  is checked by the same characterisation tests. Its cost is real (the full plan is about
  27 PERT hours), which is why it scores 3 on cost. Its risk stays low only because the
  tests come first (gate in governance §4).
- **A3** would give the cleanest code but throws away behaviour that has been validated
  in use: 18 views, form validation rules, billing rules. All of it would have to be
  re-specified, and the only specification is the code itself. It cannot be delivered in
  24 h. Until it is complete, two systems run side by side. It also changes the UI (K3).
- **A4** adds network calls, service authentication, distributed data and deployment of
  several services. For a system of 648 SLOC and one SQLite database, that complexity
  is not justified: the problems are inside the code, not in how it scales. Billing reads
  patient, medicine and test data, so splitting the data would need synchronisation that
  does not exist today.

### Sensitivity

The only plausible change in weighting that could alter the ranking is a sponsor who
values cost and speed above all. Scaling B1 + B2 up (other weights re-normalised):

| B1 + B2 combined weight | A1 | A2 |
|---|---|---|
| 0.30 (as above) | 3.50 | **4.10** |
| 0.46 | 3.85 | **3.96** |
| 0.52 | **3.97** | 3.91 |
| 0.60 | **4.14** | 3.84 |

A1 overtakes A2 only when cost and time together carry more than about half of the
decision, and even then A1 fails the knock-out constraints. **The choice of A2 is robust.**

## 4. Decision: A2, incremental modular monolith (strangler within the monolith)

1. **Safety net before change.** Characterisation tests pin down current behaviour,
   including known bugs as strict `xfail` (#5). No refactoring PR is merged before them.
2. **Fix the dangerous defects in place first**, while the structure is still the legacy
   one: shared state (#10), configuration and secrets (#7), data and credentials out of
   git (#8), hashing (#11) and roles (#12). Each is a small, test-guarded change, and the
   security risk drops early, even if later steps are cut.
3. **Then restructure**: app factory and blueprints (#9). URLs stay identical; only
   endpoint names gain a blueprint prefix, and the 16 `url_for` references are updated in
   the same PR. Areas move one at a time; the legacy `Routes.py` shrinks until it is gone.
4. **Then reduce complexity** inside the new structure: service layer for billing and
   patient update (#14).
5. **Then upgrade the stack** one dependency group per step (#15). This is safer *after*
   the restructuring: fewer places touch the changed APIs, and the tests are in place.
6. **CI from step 2 onwards** (#18) turns the tests and quality gates into a merge
   condition for every later step.

**Why "strangler".** The new structure grows around the old one and takes over one
business area at a time, while the application stays releasable after every PR. If the
window closes mid-way, what is merged still works, and what is left is a smaller legacy
remainder. A big-bang cut-over would leave a broken half.

## 5. Target architecture

### Package structure

```text
hms/                        repository root
  hms/                      application package (moved one level down: no more "folder must be named hms")
    __init__.py             create_app(config_name) - app factory, registers extensions and blueprints
    config.py               BaseConfig / DevelopmentConfig / TestingConfig / ProductionConfig; secrets only from env
    extensions.py           db = SQLAlchemy(), csrf = CSRFProtect()
    models.py               ORM models (+ UserStore.role, password hash)
    cli.py                  flask init-db, flask seed-demo, flask migrate-passwords
    auth/                   blueprint: /, /login, /index, /logout; role_required decorator
    patients/               blueprint: /CreatePatient, /DeletePatient, /deletepatient2, /SearchPatient,
                            /UpdatePatient, /UpdatePatient2, /ViewAllPatients
    pharmacy/               blueprint: /GetPatientDetails/Medicine, /IssueMedicine, /medicine_update
    diagnostics/            blueprint: /GetPatientDetails/Diagnostics, /Diagnostics, /updatetest
    billing/                blueprint: /FinalBilling, /Discharge
      services.py           bill calculation, independent of HTTP (unit-tested)
    templates/, static/     unchanged files (only url_for endpoint names updated)
  tests/                    characterisation, unit and isolation tests
  scripts/                  metrics, diagrams, migrations
  Dockerfile, docker-compose.yml, .github/workflows/
```

Each blueprint package holds `routes.py` (HTTP only), `forms.py`, and `services.py` where
there is business logic. Forms no longer query the database at class-definition time
(F16): choices are filled in the view.

### Layers and dependencies

```mermaid
flowchart TB
    subgraph Web["HTTP layer: blueprints"]
        AUTH[auth]
        PAT[patients]
        PHA[pharmacy]
        DIA[diagnostics]
        BIL[billing]
    end
    subgraph Domain["Service layer"]
        BS[billing.services<br/>room, medicine, test charges]
        PS[patients.services<br/>update rules]
    end
    subgraph Infra["Infrastructure"]
        EXT[extensions<br/>db, csrf]
        MOD[models]
        CFG[config<br/>env-based secrets]
    end
    FACT[create_app] --> CFG
    FACT --> EXT
    FACT --> Web
    AUTH -. role_required .-> PAT & PHA & DIA & BIL
    BIL --> BS
    PAT --> PS
    Web --> MOD
    Domain --> MOD
    MOD --> EXT
```

Dependencies point downwards only: views → services → models → extensions. Nothing imports
the app object (`from hms import app` disappears), which removes the import cycles F15.

### Request state: legacy vs target

```mermaid
sequenceDiagram
    autonumber
    participant U1 as Desk user 1
    participant U2 as Desk user 2
    participant App as Legacy app (module globals)
    U1->>App: POST /UpdatePatient (id=111111111)
    App->>App: global pid = 111111111
    U2->>App: POST /UpdatePatient (id=111111112)
    App->>App: global pid = 111111112
    U1->>App: POST /UpdatePatient2 (new name)
    App-->>U1: updates patient 111111112 (user 2's patient)
```

In the target design, the patient id and the medicine/test cart travel with the request
(hidden form field / URL parameter) or in the user's own signed session. They are never
held in a module variable. The two-client test from #5 reproduces exactly this sequence.

## 6. Data and dependency migration approach

| Change | Approach | Rollback |
|---|---|---|
| Add `role` column to `user_store`, fill from the login suffix | Idempotent script: `ALTER TABLE ADD COLUMN` only if the column is missing; backup of the SQLite file first | Restore backup |
| Hash passwords | Idempotent script hashes only values that are not already hashes; backup first. Hashes are irreversible | Restore backup (the only way) |
| Schema creation | `flask init-db` (`db.create_all()`); no migration framework (Alembic is Won't for this release) | Re-create, restore backup |
| Flask 1.1 → 3.x, Flask-SQLAlchemy 2.4 → 3.x, SQLAlchemy 1.3 → 2.x, WTForms 2.3 → 3.x | One group per PR, full test run after each; every breaking change logged in `docs/migration_log.md`. Known in advance: `wtforms.fields.html5` removed, `FLASK_ENV` removed, Flask-SQLAlchemy 3 needs an app context for queries | Revert the PR; previous image tag |

## 7. Roadmap

| Step | Issue | Phase | Success criteria addressed | Status |
|---|---|---|---|---|
| Baseline and metrics | #1 | 1 | all (baselines) | done |
| Governance, backlog | #3 | 2 | — | in review |
| This strategy | #4 | 3 | — | in progress |
| Reproducible environment | #6 | 4 | SC11 (prerequisite) | planned |
| Characterisation tests | #5 | 4 | SC6, SC7 | planned |
| Remove shared state | #10 | 5 | SC4 | planned |
| Config and secrets | #7 | 5 | SC1, SC2 | planned |
| DB and credentials out of git, init-db | #8 | 5 | SC1 | planned |
| Password hashing + migration | #11 | 5 | SC1 | planned |
| Role field + role_required | #12 | 5 | SC5 | planned |
| CI pipeline | #18 | 5→6 | SC11 (CI part) | planned |
| App factory and blueprints | #9 | 5 | SC10, SC9 | planned |
| Crash path fixes | #13 | 5 | SC6 | planned |
| *Stretch:* dependency upgrade | #15 | 5 | SC3, SC11 | stretch |
| *Stretch:* Docker | #17 | 6 | SC12 | stretch |
| *Stretch:* service layer | #14 | 5 | SC8, SC10 | stretch |
| *Stretch:* style, release | #16, #19 | 5, 6 | SC9 | stretch |
| Evaluation, rollback drill | #20 | 7 | all (verification), SC12 | planned |
| Final documents | #21 | 8 | — | planned |

## 8. Risks specific to this strategy

| Risk | Mitigation |
|---|---|
| Characterisation tests are too coarse to catch a regression | Assert status codes, redirects, flash messages *and* database state after each action; coverage gate |
| Endpoint renames break a template link that has no test | Grep check in the #9 PR: every `url_for('…')` target must exist (`app.url_map`); smoke test renders every page |
| Doing security fixes before restructuring means touching code that will move | Accepted: the fixes are small, the risk reduction comes early, and the tests carry over unchanged |
| The upgrade (#15) is stretch, so the release may still ship the 2020 stack | Stated openly in the success-criteria check (SC3, SC11). It is first in the stretch order |
