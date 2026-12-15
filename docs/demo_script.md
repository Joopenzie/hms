# Live demo script (about 5 minutes)

Shows, in this order: the code before and after, green CI, the user-isolation test,
a login against a hashed password, and the Docker start. Every step has a fallback,
in case the network or Docker fails during the defence.

## Before the defence (not on screen)

```sh
cd hms && git checkout master && git pull
. .venv/bin/activate                                   # Python 3.12, requirements-dev.txt installed
export SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
docker compose build                                   # so that "up" takes seconds
```

- Open browser tabs: the GitHub Actions page (last master run), release v2.0.0, and
  `http://localhost:8000` (it stays empty until step 5).
- Choose a demo password and remember it: `export DEMO_PASSWORD_DESK='Demo@2026A'`.
- **Fallback for everything:** `docs/evidence/` holds the saved output of each step
  below.

## 1. Before and after in the code (60 s)

```sh
git show v0-legacy-baseline:Routes.py | sed -n 9,12p        # the module globals: pid, issue_med, add_test
git show v0-legacy-baseline:Routes.py | grep -n "password=request"   # plaintext comparison in SQL
grep -n "check_password" hms/auth/routes.py                  # now: hash check
ls hms/                                                      # blueprints instead of one file
```

Say: "One 429-line file with shared globals and plaintext passwords became an app
factory with six blueprints; the URLs and screens are the same."

## 2. Green CI (40 s)

Show the last run on `master` in the browser:

- the four jobs: `test`, `security`, `metrics`, `image`;
- in `test`: the coverage line and `killed=6 survived=0 skipped=0`;
- in `security`: pip-audit "No known vulnerabilities".

Say: "Branch protection requires `test` and `security`; nothing reaches master
without them."

Fallback: `docs/evidence/ci/run_49542316077_master.log`.

## 3. User isolation test (60 s)

```sh
python -m pytest -v -k test_two_
```

Show the three `PASSED` lines. Then show the 2020 result in
`docs/evidence/tests/legacy_characterisation.txt`, where the same tests were `XFAIL`
on the old code.

Say: "Two desk users each open a different patient; user 1 saves. In 2020, user 2's
patient was overwritten. Now each user's selection lives in their own session."

## 4. Login against a hashed password (60 s)

```sh
export HMS_ENV=development                                   # default database: instance/HMS.db
flask init-db && flask seed-demo | grep demo0001@A
sqlite3 instance/HMS.db "SELECT login, substr(password,1,30), role FROM user_store"
flask run                                                    # log in at http://localhost:5000 as demo0001@A
```

Show the stored value. It starts with `scrypt:`, not the password, and the role is
in its own column. Log in with the right password, then with a wrong one ("Invalid
credentials!").

Fallback, if there is no `sqlite3` CLI:
`python -c "import sqlite3; print(sqlite3.connect('instance/HMS.db').execute('select login, password, role from user_store').fetchall())"`.

## 5. Docker start (60 s)

```sh
docker compose up -d
docker compose ps                                            # STATUS: healthy
curl -s localhost:8000/healthz                               # {"database":"ok","status":"ok"}
docker compose exec web id                                   # uid=10001(hms): not root
docker compose exec -e DEMO_PASSWORD_DESK web flask seed-demo
```

Log in at `http://localhost:8000` and open "View all patients".

Fallback: `docs/evidence/docker/docker_17.txt`.

## 6. Close (20 s)

Open release v2.0.0 (its notes come from `CHANGELOG.md`) and `docs/evaluation.md`
section 3.

Say: "All twelve success criteria are met; two only after the first evaluation run
exposed them, and both runs are in the evidence."

## After the demo

```sh
docker compose down -v      # the local instance/HMS.db can stay; it is git-ignored
```
