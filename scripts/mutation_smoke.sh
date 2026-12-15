#!/usr/bin/env bash
# Mutation smoke test: do the tests notice deliberate bugs?
#
# Usage (from anywhere inside the repository, clean working tree for the targets):
#   scripts/mutation_smoke.sh [python_executable]
#
# Each mutation edits one source file with sed, runs the test suite (stopping at
# the first failure), and restores the file from git. A mutation is "killed"
# when the suite fails. A mutation whose pattern no longer matches is reported
# as SKIPPED, so a refactoring cannot silently disable it.
# Until #9 every mutation targeted Routes.py; since #9 each names its blueprint.

set -u
PY="${1:-python}"
cd "$(git rev-parse --show-toplevel)" || exit 1

TARGETS="hms/auth/routes.py hms/patients/routes.py hms/patients/services.py hms/pharmacy/routes.py hms/billing/routes.py hms/billing/services.py"
if ! git diff --quiet -- $TARGETS; then
  echo "uncommitted changes in $TARGETS; refusing to mutate them." >&2
  exit 2
fi

killed=0; survived=0; skipped=0
mutate() {
  local name="$1" target="$2" expr="$3"
  sed -i "$expr" "$target"
  if git diff --quiet -- "$target"; then
    echo "SKIPPED   $name (pattern not found)"; skipped=$((skipped + 1))
  else
    if "$PY" -m pytest -q -x -p no:cacheprovider > /dev/null 2>&1; then
      echo "SURVIVED  $name"; survived=$((survived + 1))
    else
      echo "KILLED    $name"; killed=$((killed + 1))
    fi
  fi
  git checkout -q -- "$target"
}

mutate "billing: general ward rate 2000 -> 2001"   hms/billing/services.py '/general ward/s/2000/2001/'
mutate "pharmacy: stock not decremented"            hms/pharmacy/routes.py  's/new_quant = current_quant-med_quant/new_quant = current_quant/'
mutate "update: address not saved"                  hms/patients/routes.py  '0,/update({"address": address})/s//update({"address": "x"})/'
mutate "discharge: wrong status value"              hms/billing/routes.py   "s/patient.status = 'Discharged'/patient.status = 'Discharge'/"
mutate "access: pharmacy page open to desk role"    hms/pharmacy/routes.py  "0,/@role_required(PHARMACY)/s//@role_required(DESK)/"
mutate "login: password not checked"                hms/auth/routes.py      "s/user is not None and user.check_password(request.form.get('password'))/user is not None/"

echo "killed=$killed survived=$survived skipped=$skipped"
[ "$survived" -eq 0 ] && [ "$skipped" -eq 0 ]
