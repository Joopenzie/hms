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
