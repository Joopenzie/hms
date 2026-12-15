#!/usr/bin/env bash
# One step of the dependency upgrade (issue #15): install requirements-dev.txt into
# the given interpreter's environment, run the full suite, record the result.
#
# usage: bash scripts/upgrade_step.sh <python> <step-name> > docs/evidence/upgrade/<step>.txt
set -u
PY=${1:?python}
STEP=${2:?step name}
cd "$(git rev-parse --show-toplevel)" || exit 1
echo "# Upgrade step: $STEP"
echo "# date: $(date '+%Y-%m-%d %H:%M %z'), base commit $(git rev-parse --short HEAD)"
echo "# python: $("$PY" --version 2>&1)"
echo "## requirements.txt"
cat requirements.txt
echo "## pip install -r requirements-dev.txt"
"$PY" -m pip install -q -r requirements-dev.txt 2>&1 | tail -15
echo "install exit=${PIPESTATUS[0]}"
echo "## pip check"
"$PY" -m pip check 2>&1 | tail -5
echo "## python -m pytest -q -p no:cacheprovider"
"$PY" -m pytest -q -p no:cacheprovider -W default 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error" | tail -25
echo "## DeprecationWarnings by source (top 8)"
"$PY" -m pytest -q -p no:cacheprovider -W default 2>&1 | grep -E "Warning: " | sed -E 's/^ +//' | sort | uniq -c | sort -rn | head -8
echo "## pip-audit -r requirements.txt"
"$PY" -m pip_audit -r requirements.txt 2>&1 | grep -E "^Found|^No known|^Name|^-|^[a-z]" | head -30
