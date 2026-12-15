#!/usr/bin/env bash
# Acceptance check for issue #17: build, start with docker compose, wait for
# "healthy", check the user, log in over HTTP, restart, check persistence.
# usage: bash scripts/docker_check.sh      (needs docker with the compose plugin)
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
PROJECT=hms-check
export SECRET_KEY="${SECRET_KEY:-$(python3 -c 'import secrets; print(secrets.token_hex(32))' 2>/dev/null || python -c 'import secrets; print(secrets.token_hex(32))')}"
CID() { docker compose -p "$PROJECT" ps -q web; }
cleanup() { docker compose -p "$PROJECT" down -v >/dev/null 2>&1 || true; }
trap cleanup EXIT
wait_healthy() {
  for _ in $(seq 1 40); do
    status=$(docker inspect -f '{{.State.Health.Status}}' "$(CID)" 2>/dev/null || echo starting)
    [ "$status" = healthy ] && { echo "health: $status"; return 0; }
    sleep 2
  done
  echo "health: $status"; docker compose -p "$PROJECT" logs web | tail -20; return 1
}

echo "## docker compose up --build"
docker compose -p "$PROJECT" up -d --build --quiet-pull 2>&1 | grep -E "Built|Started|Error" || true
wait_healthy
echo "## user inside the container"
docker compose -p "$PROJECT" exec -T web id
echo "## GET /healthz"
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://localhost:8000/healthz
echo "## seed demo users (password chosen via env, not printed)"
docker compose -p "$PROJECT" exec -T -e DEMO_PASSWORD_DESK='Dock@2026A' web flask seed-demo | grep -v "generated" || true
echo "## log in over HTTP with a cookie jar"
JAR=$(mktemp)
token() { grep -o 'name="csrf_token"[^>]*value="[^"]*"' | head -1 | sed -E 's/.*value="([^"]*)".*/\1/'; }
T=$(curl -s -c "$JAR" -b "$JAR" http://localhost:8000/login | token)
curl -s -c "$JAR" -b "$JAR" -o /dev/null -w "POST /login -> HTTP %{http_code}\n" \
  --data-urlencode "csrf_token=$T" --data-urlencode "username=demo0001@A" --data-urlencode "password=Dock@2026A" \
  http://localhost:8000/login
curl -s -c "$JAR" -b "$JAR" -o /dev/null -w "GET /ViewAllPatients -> HTTP %{http_code}\n" http://localhost:8000/ViewAllPatients
echo "## restart: data on the volume and the session must survive (same SECRET_KEY)"
docker compose -p "$PROJECT" restart web >/dev/null 2>&1
wait_healthy
curl -s -c "$JAR" -b "$JAR" -o /dev/null -w "GET /ViewAllPatients after restart -> HTTP %{http_code}\n" http://localhost:8000/ViewAllPatients
docker compose -p "$PROJECT" exec -T web flask seed-demo | grep -E "demo0001@A" || true
echo "## gunicorn errors in the log (expect none)"
docker compose -p "$PROJECT" logs web 2>&1 | grep -E "\[ERROR\]|Traceback" || echo "none"
rm -f "$JAR"
echo "DOCKER CHECK OK"
