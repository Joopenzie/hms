#!/usr/bin/env bash
# Mutation smoke test: do the characterisation tests notice deliberate bugs?
#
# Usage (from the repository root, clean working tree for the target file):
#   scripts/mutation_smoke.sh [python_executable] [target_file]
#
# Each mutation edits the target file with sed, runs the test suite (stopping at
# the first failure), and restores the file from git. A mutation is "killed"
# when the suite fails. Mutations that do not apply (the code has moved) are
# reported as such. Written for the legacy layout (Routes.py); adapt the
# patterns when the code moves (#9).

set -u
PY="${1:-python}"
TARGET="${2:-Routes.py}"
cd "$(git rev-parse --show-toplevel)" || exit 1

if ! git diff --quiet -- "$TARGET"; then
  echo "$TARGET has uncommitted changes; refusing to mutate it." >&2
  exit 2
fi

killed=0; survived=0; skipped=0
mutate() {
  local name="$1" expr="$2"
  sed -i "$expr" "$TARGET"
  if git diff --quiet -- "$TARGET"; then
    echo "SKIPPED   $name (pattern not found)"; skipped=$((skipped + 1))
  else
    if "$PY" -m pytest -q -x -p no:cacheprovider > /dev/null 2>&1; then
      echo "SURVIVED  $name"; survived=$((survived + 1))
    else
      echo "KILLED    $name"; killed=$((killed + 1))
    fi
  fi
  git checkout -q -- "$TARGET"
}

mutate "billing: general ward rate 2000 -> 2001"   's/charges = 2000/charges = 2001/'
mutate "pharmacy: stock not decremented"            's/new_quant = current_quant-med_quant/new_quant = current_quant/'
mutate "update: address not saved"                  '0,/update({"address": address})/s//update({"address": "x"})/'
mutate "discharge: wrong status value"              "s/patient.status = 'Discharged'/patient.status = 'Discharge'/"
mutate "access: pharmacy page open to desk role"    "0,/check_session() != 'pharmacy_executive'/s//check_session() != 'registration_desk_executive'/"
mutate "login: password not checked"                "s/UserStore.query.filter_by(login=request.form.get('username'), password=request.form.get('password'))/UserStore.query.filter_by(login=request.form.get('username'))/"

echo "killed=$killed survived=$survived skipped=$skipped"
[ "$survived" -eq 0 ]
