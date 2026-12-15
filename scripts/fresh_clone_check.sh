#!/usr/bin/env bash
# Acceptance check for issue #8: a fresh clone + `flask init-db` + `flask seed-demo`
# gives a working app, and no database or credential file is tracked.
#
# usage: bash scripts/fresh_clone_check.sh <python-with-requirements> [git-ref]
set -euo pipefail
PY=${1:?python interpreter}
REF=${2:-HEAD}
REPO=$(git rev-parse --show-toplevel)
SHA=$(git -C "$REPO" rev-parse --short "$REF")
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

echo "# fresh clone of $SHA into a temporary folder named \"clone\" (since #9 the folder name does not matter)"
git clone -q --no-hardlinks "$REPO" "$WORK/clone"
git -C "$WORK/clone" checkout -q "$SHA"
cd "$WORK/clone"

echo "## tracked database / credential files (expect none)"
git ls-files | grep -iE '\.(db|sqlite3?)$|\.db\.sql$|credential|(^|/)\.env$' || echo "none"

export HMS_ENV=development   # what .env.example suggests for a local run
echo "## flask init-db"
"$PY" -m flask init-db
echo "## flask seed-demo"
"$PY" -m flask seed-demo | tee "$WORK/seed.txt" | sed -E 's/password [^ ]+  \(generated/password <redacted>  (generated/'

echo "## log in with every generated demo account"
"$PY" - "$WORK/seed.txt" <<'PYCODE'
import os, re, sys
sys.path.insert(0, os.getcwd())
from hms import create_app
app = create_app()  # same settings and database as the flask commands above
app.config["WTF_CSRF_ENABLED"] = False  # the test client cannot fetch CSRF tokens
users = re.findall(r"^(\S+@[APD]) created, password (\S+)", open(sys.argv[1]).read(), re.M)
ok = True
for login, password in users:
    client = app.test_client()
    page = client.post("/login", data={"username": login, "password": password},
                       follow_redirects=True).get_data(as_text=True)
    passed = "Login successful!" in page
    ok &= passed
    print("[%s] login %s" % ("PASS" if passed else "FAIL", login))
print("FRESH CLONE OK" if ok and len(users) == 3 else "FRESH CLONE FAILED")
sys.exit(0 if ok and len(users) == 3 else 1)
PYCODE

echo "## git status after setup (instance/HMS.db must be ignored, not untracked)"
git status --porcelain --untracked-files=all | grep -v '__pycache__' || echo "clean"
