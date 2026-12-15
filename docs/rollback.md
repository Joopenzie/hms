# Rollback plan

How to undo a release of HMS, from the most to the least common case. Every step
below was rehearsed on throw-away copies with `scripts/rollback_drill.sh`; the log
is [`evidence/rollback_drill.txt`](evidence/rollback_drill.txt) (issue #20).

## What can and cannot be undone

| Change made by an upgrade | Reversible by code? | How to undo it |
|---|---|---|
| New application code | yes | deploy the previous tag or image |
| `user_store.role` column added by `flask upgrade-db` | no down-migration is provided | restore the backup |
| Plaintext passwords replaced by hashes (`flask upgrade-db`) | **no**: a hash cannot be turned back into the password | restore the backup |
| Rows written after the upgrade (patients, medicines, tests) | — | lost on restore; re-enter them, or export them before restoring |

Hence the rule: **a rollback across `flask upgrade-db` is a restore of the
backup, never a reverse migration.** The drill shows why: the 2020 code on the
upgraded database cannot log anyone in (step B1), and it works again on the
restored file (step A3 + B2).

## Before every upgrade

1. Note the running version: `git describe --tags` or the image tag.
2. Back up the database. `flask upgrade-db` does this itself when it changes
   anything. It copies the SQLite file to `<db>.bak-YYYYMMDD-HHMMSS` next to the
   original and prints the path. For a manual backup, stop the app (or the
   container) and copy the file. In Docker the file is `/data/HMS.db` on the
   volume `hms-data`.
3. Keep the previous image: do not delete the old tag (`hms:v2.0.0`, …).

## Rollback procedures

### 1. Code only (no `upgrade-db` was run since the previous release)

- Local: `git checkout <previous tag>`, reinstall `requirements.txt`, restart.
- Docker: run the previous image on the same volume:
  `docker run -d -v hms-data:/data -e SECRET_KEY=... -p 8000:8000 hms:<previous tag>`.
  With compose, set `image:` to the previous tag and run `docker compose up -d`
  without `--build`.
- Check: `GET /healthz` returns 200, and a user can log in. Drill step C shows the
  container rollback from a candidate image to `hms:v2.0.0`: healthy, `/healthz` 200,
  the user created before the rollback still exists and can log in.

### 2. Code and data (the upgrade ran `flask upgrade-db`)

1. Stop the application, so nothing writes to the database.
2. Replace the database with the backup made before the upgrade:
   `cp HMS.db.bak-<timestamp> HMS.db`. In Docker, copy it into the volume with a
   one-off container, for example
   `docker run --rm -v hms-data:/data alpine cp /data/HMS.db.bak-<timestamp> /data/HMS.db`.
3. Deploy the previous code or image (procedure 1).
4. Check: the file's checksum equals the backup's, `/healthz` (v2.0.0 and later)
   returns 200, and a user can log in with the password from before the upgrade.

The drill restores a database migrated from the 2020 format and runs the 2020
code (`v0-legacy-baseline`) on it. The checksum is equal to the original, and the
legacy login works again.

### 3. Back to the 2020 version (`v0-legacy-baseline`)

This works as procedure 2 with the tag `v0-legacy-baseline`, but only on Python 3.8
with the 2020 requirements. That version has the known vulnerabilities and
defects listed in `evidence/baseline/FINDINGS.md`. Use it only as a last resort,
not as a normal target.

## Limits of the drill

- It uses SQLite files built by the test harness, not production data.
- Container step C rolls back between two images with the same schema (HEAD of
  #20 and v2.0.0). No released version so far changes the schema after v2.0.0,
  so a schema rollback inside Docker has not been rehearsed beyond procedure 2.
- There is no automatic rollback (for example on a failed health check). It is a
  manual, documented procedure.
