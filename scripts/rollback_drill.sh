#!/usr/bin/env bash
# Rollback drill (#20, docs/rollback.md). Rehearses the three rollbacks on
# throw-away copies; nothing in the working tree or the real database changes.
#
#   A. data:      flask upgrade-db, then restore its automatic backup
#   B. code:      v2.0.0 -> v0-legacy-baseline, which works only on the restored data
#   C. container: run a candidate image, roll back to the image of the previous release
#
# usage: bash scripts/rollback_drill.sh <python-3.12-with-requirements> <python-3.8-with-legacy-stack> [skip-docker]
# The log is meant to be saved as docs/evidence/rollback_drill.txt.
set -euo pipefail
PY=${1:?python 3.12 with requirements-dev.txt}
PY38=${2:?python 3.8 with the legacy requirements}
SKIP_DOCKER=${3:-}
REPO=$(git rev-parse --show-toplevel)
cd "$REPO"
WORK=$(mktemp -d)
LEGACY="$WORK/legacy/hms"          # the 2020 code imports itself as package "hms"
PROJECT=hms-drill
winpath() { if command -v cygpath > /dev/null 2>&1; then cygpath -m "$1"; else echo "$1"; fi; }
sha() { sha256sum "$1" | cut -c1-16; }
cleanup() {
  git worktree remove --force "$LEGACY" > /dev/null 2>&1 || true
  git worktree remove --force "$WORK/release" > /dev/null 2>&1 || true
  if [ -z "$SKIP_DOCKER" ]; then
    docker rm -f "$PROJECT" > /dev/null 2>&1 || true
    docker volume rm "$PROJECT-data" > /dev/null 2>&1 || true
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT

echo "# Rollback drill"
echo "date:   $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "commit: $(git rev-parse --short HEAD) ($(git describe --tags --always))"
echo "python: $("$PY" --version 2>&1) / legacy $("$PY38" --version 2>&1)"
echo

echo "## A0. a database as the 2020 version left it (plaintext passwords, no role column)"
DB="$WORK/HMS.db"
"$PY" -c "import sys; sys.path[:0] = ['tests']; from pathlib import Path; from legacy_harness import build_database; build_database(Path(sys.argv[1]), legacy=True)" "$(winpath "$DB")"
"$PY" - "$(winpath "$DB")" <<'EOF'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1])
cols = [r[1] for r in c.execute("PRAGMA table_info(user_store)")]
print("user_store columns:", ", ".join(cols))
print("users: %d, patients: %d" % (c.execute("SELECT count(*) FROM user_store").fetchone()[0],
                                   c.execute("SELECT count(*) FROM patient_details").fetchone()[0]))
EOF
ORIGINAL=$(sha "$DB")
echo "sha256 (first 16): $ORIGINAL"
echo

echo "## A1. legacy code v0-legacy-baseline on that database"
git worktree add -q --detach "$LEGACY" v0-legacy-baseline
cp "$DB" "$LEGACY/HMS.db"
"$PY38" scripts/rollback_login.py legacy "$(winpath "$LEGACY")" desk0001@A Desk@1234A
echo

echo "## A2. upgrade with the current code: flask upgrade-db (makes the backup itself)"
export HMS_ENV=development SECRET_KEY=drill-not-a-real-secret-0123456789
DATABASE_URL="sqlite:///$(winpath "$DB")" "$PY" -m flask --app hms upgrade-db 2>&1 | sed -E "s#$(winpath "$WORK")#<tmp>#"
BACKUP=$(ls "$WORK"/HMS.db.bak-* | head -1)
echo "backup sha256 (first 16): $(sha "$BACKUP")  (equal to the original: $([ "$(sha "$BACKUP")" = "$ORIGINAL" ] && echo yes || echo NO))"
echo "upgraded sha256 (first 16): $(sha "$DB")"
"$PY" scripts/rollback_login.py current "$(winpath "$DB")" desk0001@A Desk@1234A
echo

echo "## B1. code-only rollback: legacy code on the UPGRADED database (expected to fail)"
cp "$DB" "$LEGACY/HMS.db"
if "$PY38" scripts/rollback_login.py legacy "$(winpath "$LEGACY")" desk0001@A Desk@1234A; then
  echo "UNEXPECTED: legacy login worked on hashed passwords"; exit 1
else
  echo "as expected: hashes cannot be turned back into passwords, so the data must be restored"
fi
echo

echo "## A3 + B2. rollback: stop the app, restore the backup, start the previous code"
cp "$BACKUP" "$DB"
echo "restored sha256 (first 16): $(sha "$DB")  (equal to the original: $([ "$(sha "$DB")" = "$ORIGINAL" ] && echo yes || echo NO))"
[ "$(sha "$DB")" = "$ORIGINAL" ]
cp "$DB" "$LEGACY/HMS.db"
"$PY38" scripts/rollback_login.py legacy "$(winpath "$LEGACY")" desk0001@A Desk@1234A
echo

if [ -n "$SKIP_DOCKER" ]; then
  echo "## C. container rollback skipped (third argument given)"
  echo "DRILL OK (A, B)"
  exit 0
fi

echo "## C. container rollback: candidate image -> image of the previous release (v2.0.0)"
git worktree add -q --detach "$WORK/release" v2.0.0
docker build -q -t hms:v2.0.0 "$WORK/release" > /dev/null
docker build -q -t hms:candidate . > /dev/null
echo "images: hms:candidate ($(git rev-parse --short HEAD)), hms:v2.0.0 ($(git rev-parse --short 'v2.0.0^{commit}'))"
docker volume create "$PROJECT-data" > /dev/null
start() {
  docker run -d --name "$PROJECT" -p 8001:8000 -v "$PROJECT-data:/data" \
    -e SECRET_KEY="$SECRET_KEY" -e HMS_ENV=production -e SESSION_COOKIE_SECURE=false "$1" > /dev/null
  for _ in $(seq 1 40); do
    [ "$(docker inspect -f '{{.State.Health.Status}}' "$PROJECT")" = healthy ] && break
    sleep 2
  done
  echo "$1: $(docker inspect -f '{{.State.Health.Status}}' "$PROJECT"), image $(docker inspect -f '{{.Config.Image}}' "$PROJECT")"
}
login_http() {
  local jar token
  jar=$(mktemp)
  token=$(curl -s -c "$jar" -b "$jar" http://localhost:8001/login | grep -o 'name="csrf_token"[^>]*value="[^"]*"' | head -1 | sed -E 's/.*value="([^"]*)".*/\1/')
  curl -s -c "$jar" -b "$jar" -o /dev/null --data-urlencode "csrf_token=$token" \
    --data-urlencode "username=demo0001@A" --data-urlencode "password=Dril@2026A" http://localhost:8001/login
  echo "GET /ViewAllPatients -> HTTP $(curl -s -c "$jar" -b "$jar" -o /dev/null -w '%{http_code}' http://localhost:8001/ViewAllPatients)"
  rm -f "$jar"
}
start hms:candidate
docker exec -e DEMO_PASSWORD_DESK='Dril@2026A' "$PROJECT" flask seed-demo | grep "demo0001@A"
login_http
echo "-- roll back: stop the candidate, start the previous image on the same volume"
docker rm -f "$PROJECT" > /dev/null
start hms:v2.0.0
echo "GET /healthz -> HTTP $(curl -s -o /dev/null -w '%{http_code}' http://localhost:8001/healthz)"
docker exec "$PROJECT" flask seed-demo | grep "demo0001@A"
login_http
echo
echo "DRILL OK (A, B, C)"
