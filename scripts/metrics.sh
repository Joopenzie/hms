#!/usr/bin/env bash
# Collect code-quality, security and repository metrics into one directory.
#
# Usage (from the repository root):
#   scripts/metrics.sh <output_dir> [python_executable]
#
#   scripts/metrics.sh docs/evidence/baseline /c/dev/venvs/legacy-py38/Scripts/python.exe
#   scripts/metrics.sh docs/evidence/after    .venv/bin/python
#
# The python executable must have the project's runtime dependencies AND the
# pinned tools from requirements-metrics.txt installed (pylint needs to import
# Flask to resolve names; pytest needs the app).
#
# The same script is used for the "before" and "after" snapshots. It detects
# the package layout:
#   - legacy:  the repository root itself is the package (./__init__.py)
#   - target:  the package lives in ./hms/ (./hms/__init__.py)
#
# Tools exit non-zero when they find problems; that is expected here, so their
# exit codes are recorded in tool_exit_codes.txt instead of aborting the run.

set -u

OUT="${1:?usage: scripts/metrics.sh <output_dir> [python]}"
PY="${2:-python}"
REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT" || exit 1
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
# Path handed to the tools as an argument. On Git Bash (Windows) a native
# Python does not understand /c/... paths inside "format:path" arguments.
if command -v cygpath > /dev/null 2>&1; then OUT_ARG="$(cygpath -m "$OUT")"; else OUT_ARG="$OUT"; fi

if [ -f hms/__init__.py ]; then
  LAYOUT="target"; SRC="hms"; PYLINT_CWD="."; PYLINT_TARGET="hms"
elif [ -f __init__.py ]; then
  LAYOUT="legacy"; SRC="."; PYLINT_CWD=".."; PYLINT_TARGET="$(basename "$REPO_ROOT")"
else
  echo "Cannot find the hms package (no ./__init__.py or ./hms/__init__.py)" >&2
  exit 1
fi

# Non-production code is excluded from the code metrics.
EXCLUDE_GLOBS="*scripts*,*tests*,*docs*,*venv*"
BANDIT_EXCLUDE="./scripts,./tests,./docs,./.venv,./venv"

EXIT_LOG="$OUT/tool_exit_codes.txt"
: > "$EXIT_LOG"
record() { echo "$1: exit $2" >> "$EXIT_LOG"; }

{
  echo "date:        $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "commit:      $(git rev-parse HEAD)"
  echo "describe:    $(git describe --tags --always)"
  echo "layout:      $LAYOUT (source: $SRC)"
  echo "python:      $("$PY" --version 2>&1)"
  echo "tools:"
  "$PY" -m pip freeze 2>/dev/null | grep -iE '^(radon|pylint|astroid|bandit|pip[-_]audit|pytest|pytest-cov|coverage)==' | sed 's/^/  /'
} > "$OUT/environment.txt"

echo "[1/7] radon (complexity, maintainability, raw LOC)"
"$PY" -m radon cc -s -a -e "$EXCLUDE_GLOBS" "$SRC" > "$OUT/radon_cc.txt";   record radon_cc $?
"$PY" -m radon cc -s -j -e "$EXCLUDE_GLOBS" "$SRC" > "$OUT/radon_cc.json";  record radon_cc_json $?
"$PY" -m radon mi -s    -e "$EXCLUDE_GLOBS" "$SRC" > "$OUT/radon_mi.txt";   record radon_mi $?
"$PY" -m radon mi -s -j -e "$EXCLUDE_GLOBS" "$SRC" > "$OUT/radon_mi.json";  record radon_mi_json $?
"$PY" -m radon raw -s   -e "$EXCLUDE_GLOBS" "$SRC" > "$OUT/radon_raw.txt";  record radon_raw $?
"$PY" -m radon raw -j   -e "$EXCLUDE_GLOBS" "$SRC" > "$OUT/radon_raw.json"; record radon_raw_json $?

echo "[2/7] pylint"
# Two runs:
#  - pylint.*          default configuration (raw score)
#  - pylint_adjusted.* ignores Flask-SQLAlchemy's dynamically created members
#                      (db.Column, db.session.commit, ...), which pylint cannot
#                      see statically and reports as false-positive no-member errors.
PYLINT_ARGS=(--ignore=scripts,tests,docs,static,templates,migrations)
PYLINT_ADJUST=(--ignored-classes=SQLAlchemy,scoped_session)
( cd "$PYLINT_CWD" && "$PY" -m pylint "$PYLINT_TARGET" "${PYLINT_ARGS[@]}" --output-format=text ) > "$OUT/pylint.txt"
record pylint $?
( cd "$PYLINT_CWD" && "$PY" -m pylint "$PYLINT_TARGET" "${PYLINT_ARGS[@]}" --output-format=json2 ) > "$OUT/pylint.json"
record pylint_json $?
( cd "$PYLINT_CWD" && "$PY" -m pylint "$PYLINT_TARGET" "${PYLINT_ARGS[@]}" "${PYLINT_ADJUST[@]}" --output-format=text ) > "$OUT/pylint_adjusted.txt"
record pylint_adjusted $?
( cd "$PYLINT_CWD" && "$PY" -m pylint "$PYLINT_TARGET" "${PYLINT_ARGS[@]}" "${PYLINT_ADJUST[@]}" --output-format=json2 ) > "$OUT/pylint_adjusted.json"
record pylint_adjusted_json $?

echo "[3/7] bandit"
"$PY" -m bandit -r "$SRC" -x "$BANDIT_EXCLUDE" -f txt  -o "$OUT_ARG/bandit.txt"  -q; record bandit_txt $?
"$PY" -m bandit -r "$SRC" -x "$BANDIT_EXCLUDE" -f json -o "$OUT_ARG/bandit.json" -q; record bandit_json $?

echo "[4/7] pip-audit (known vulnerabilities in pinned dependencies)"
"$PY" -m pip_audit -r requirements.txt --progress-spinner off --desc on \
  > "$OUT/pip_audit.txt" 2>&1; record pip_audit $?
"$PY" -m pip_audit -r requirements.txt --progress-spinner off -f json \
  -o "$OUT_ARG/pip_audit.json" > /dev/null 2>&1; record pip_audit_json $?

echo "[5/7] tests and coverage"
if [ -d tests ] && ls tests/test_*.py > /dev/null 2>&1; then
  "$PY" -m pytest -q --cov="$SRC" --cov-report=term-missing \
    --cov-report="json:$OUT_ARG/coverage.json" --junitxml="$OUT_ARG/junit.xml" \
    > "$OUT/coverage.txt" 2>&1
  record pytest $?
else
  echo "No test suite found (no tests/test_*.py). Test count: 0. Coverage: 0%." > "$OUT/coverage.txt"
  record pytest "n/a (no tests)"
fi

echo "[6/7] git history"
{
  echo "## commits on HEAD"
  git rev-list --count HEAD
  echo
  echo "## authors (git shortlog -sn HEAD)"
  git shortlog -sn HEAD
  echo
  echo "## first / last commit"
  git log --reverse --format='%ad %h %s' --date=short | head -1
  git log -1 --format='%ad %h %s' --date=short
} > "$OUT/git_stats.txt"
# Churn: how many commits touched each file.
git log --name-only --format= HEAD | sed '/^$/d' | sort | uniq -c | sort -rn \
  > "$OUT/churn.txt"

echo "[7/7] summary"
"$PY" scripts/metrics_summary.py "$OUT_ARG" > "$OUT/SUMMARY.md"; record summary $?

echo "Done: $OUT"
cat "$OUT/SUMMARY.md"
