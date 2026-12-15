# Presentation outline (13 slides, about 12 minutes + demo)

Each slide: title, 3–5 points, and the table or diagram to show. Every figure is
taken from `docs/evaluation.md` or the report, so it can be defended from the
evidence files. The live demo follows slide 11 (`docs/demo_script.md`).

## 1. Re-engineering a legacy Flask Hospital Management System

- Nikita Stepanenko, group `<GROUP>`, SFT7303
- Fork of `ayushgd/hms` (2020, MIT) → release v2.0.0
- One sentence: made safe for concurrent use and cheap to change, with no rewrite
  and no UI change
- **Visual:** the login screen (`screenshots/login.jpg`) next to the green CI badge
  or Actions run

## 2. The system and its users

- Registration desk: patients, bill, discharge. Pharmacy: medicines.
  Diagnostics: tests
- Holds personal and medical data
- Stakeholders: sponsor and examiner (manage closely), staff (keep informed; UI
  must not change), IT support (deploy, roll back)
- **Visual:** stakeholder power/interest grid (`governance.md` section 2)

## 3. What was wrong (measured, not assumed)

- Plaintext passwords; role = last character of the login (F5, F6)
- Shared module globals: two users overwrite each other's patient (F4)
- Python 3.8 only, 20 known vulnerabilities (F12, F13)
- One 429-SLOC file, 0 tests, no CI (F1, F14)
- **Visual:** headline table from `FINDINGS.md`; hotspot `Routes.py` 8137

## 4. Checking the brief against the code

- 21 findings: 10 confirmed, 5 refined, 5 new, 1 rejected
- The brief's pylint ≈4.95 was measured as 0.00 (default) / 5.34 (adjusted)
- The "negative stock" bug was rejected: a validator prevents it
- **Visual:** module dependency diagram with the import cycle
  (`evidence/baseline/packages_hms.svg`)

## 5. Objectives and success criteria

- Five SMART objectives: security, concurrency, no regressions,
  maintainability, delivery
- Twelve measurable criteria, fixed before any code changed
- Each one has a baseline and a target
- **Visual:** the SC1–SC12 table (`governance.md` section 3)

## 6. Governance

- Hybrid process: phase gates + Kanban, WIP 1 (score 4.65 against Waterfall
  3.35, Kanban 3.45, Scrum 2.65)
- Gate: no refactoring before characterisation tests
- 19 issues, MoSCoW, story points + PERT (27.08 h); a capacity check led to a
  committed plan and a stretch list
- Top risks: regressions (20), time (16), AI errors (15)
- **Visual:** the GitHub Project board; the Gantt chart (`governance.md` section 6)

## 7. Strategy: why not rewrite?

- Four options scored: modular monolith 4.10, keep + patch 3.50, rewrite 2.45,
  microservices 2.05
- Knock-outs: keep + patch fails "supported Python" and "0 vulnerabilities"
- Sensitivity: the ranking holds unless cost and time carry more than half the
  weight
- Strangler within the monolith: each PR leaves a working system
- **Visual:** the decision matrix (`modernization.md` section 3)

## 8. Safety net first

- 114 characterisation tests on the untouched code: 106 pass, 8 known bugs as
  strict `xfail`; coverage of the legacy code 93 %
- The mutation smoke test kills 6 of 6 injected bugs
- Every fix: a red test run first, then green, both saved as evidence
- **Visual:** the two-user sequence diagram (`modernization.md`, "Request
  state"), then the passing isolation test

## 9. Implementation highlights

- Security: session state, secrets from the environment, hashed passwords, an
  explicit role on every route, CSRF (a new finding, #34)
- Structure: app factory and 6 blueprints; import cycles 4 → 0; a service layer;
  no function above CC 10
- Upgrade in 6 steps to Flask 3 / SQLAlchemy 2 / Python 3.12; the form HTML was
  diffed to keep the UI identical
- **Visual:** target architecture (`modernization.md` section 5), next to the
  old single file

## 10. DevOps

- CI on every PR: tests + coverage gate, mutation smoke, fresh clone, bandit,
  pip-audit, complexity gate, Docker check
- Protected `master`; 21 PRs, 110 commits, all Conventional Commits with an
  issue reference
- Docker: non-root, health check, 229 MB. Tagged release v2.0.0 with notes from
  the changelog
- **Visual:** a green Actions run with its 4 jobs; the release page

## 11. Results

- All 12 success criteria met. Two only after the first evaluation run (bandit
  Medium, pylint 7.66), and both runs are shown
- Vulnerabilities 20 → 0; coverage 0 → 96.9 %; max CC 13 → 9; largest module
  429 → 158 SLOC; pylint 5.34 → 8.09
- **Visual:** the before/after table (`evaluation.md` section 2)
- → **Live demo** (`docs/demo_script.md`)

## 12. Rollback and limits

- Hashes are irreversible → a rollback is "restore the backup", never a reverse
  migration
- Drill: old code fails on upgraded data, works after the restore (checksum
  equal); container rollback keeps the data
- Limits: SQLite, no MFA or audit log, test-client tests only. Issue #44 was
  found during the evaluation and fixed after it, test first
- **Visual:** the drill log excerpt (`evidence/rollback_drill.txt`)

## 13. What I learned and how AI was used

- Measure first, and treat the brief as a hypothesis
- Tests before refactoring; small PRs gated by CI
- Estimates vs actuals: 23.02 h planned vs 2.66 h recorded AI-pair time. The
  estimates were calibrated for working alone
- AI: Claude Code as pair programmer. Merges only with my approval; the number
  checks, red/green evidence and CI keep the AI honest; errors corrected in the
  open
- **Visual:** the estimates vs actuals table (`evidence/governance/estimates_vs_actuals.txt`)
