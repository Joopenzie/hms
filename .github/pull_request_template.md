Closes #

## What and why

## How to verify

## Checklist (Definition of Done, see docs/governance.md §9)
- [ ] Branch `feature/<issue>-<slug>` or `fix/<issue>-<slug>`; commits follow Conventional Commits with `refs #<issue>`
- [ ] Tests added or updated, and they pass (CI green)
- [ ] No new function with cyclomatic complexity > 10; no new bandit High/Medium finding
- [ ] No secrets, databases or `.env` files committed
- [ ] Docs and `docs/DEFENSE_NOTES.md` updated where relevant
- [ ] Actual hours recorded on the issue when it is closed
