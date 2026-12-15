#!/usr/bin/env bash
# Generate architecture diagrams (Mermaid sources + rendered SVG).
#
# Usage (from the repository root):
#   scripts/diagrams.sh <output_dir> <python_executable> <sqlite_db>
#
#   scripts/diagrams.sh docs/evidence/baseline /c/dev/venvs/legacy-py38/Scripts/python.exe HMS.db
#
# Produces:
#   packages_hms.mmd  module dependency graph   (pyreverse, ships with pylint)
#   classes_hms.mmd   class diagram             (pyreverse)
#   er_physical.mmd   ER diagram of the schema actually stored in <sqlite_db>
#   *.svg             renderings, if Docker is available (minlag/mermaid-cli)

set -u

OUT="${1:?usage: scripts/diagrams.sh <output_dir> <python> <sqlite_db>}"
PY="${2:?python executable required}"
DB="${3:?sqlite database required}"
MERMAID_CLI_IMAGE="minlag/mermaid-cli:11.4.2"

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT" || exit 1
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
if command -v cygpath > /dev/null 2>&1; then OUT_ARG="$(cygpath -m "$OUT")"; else OUT_ARG="$OUT"; fi

if [ -f hms/__init__.py ]; then PKG_CWD="."; PKG="hms";
else PKG_CWD=".."; PKG="$(basename "$REPO_ROOT")"; fi

echo "[1/3] pyreverse: package and class diagrams"
( cd "$PKG_CWD" && "$PY" -c "from pylint import run_pyreverse; run_pyreverse()" -o mmd -p hms -d "$OUT_ARG" \
    --ignore=scripts,tests,docs,static,templates,migrations "$PKG" )

echo "[2/3] ER diagram from $DB"
"$PY" scripts/er_from_sqlite.py "$DB" > "$OUT/er_physical.mmd"

echo "[3/3] render SVG"
if command -v docker > /dev/null 2>&1 && docker info > /dev/null 2>&1; then
  for src in "$OUT"/*.mmd; do
    name="$(basename "$src" .mmd)"
    MSYS_NO_PATHCONV=1 docker run --rm -v "$OUT_ARG:/data" "$MERMAID_CLI_IMAGE" \
      -i "/data/$name.mmd" -o "/data/$name.svg" -b white > /dev/null \
      && echo "  $name.svg" || echo "  FAILED: $name"
  done
else
  echo "  Docker not available: skipped SVG rendering (the .mmd sources render on GitHub)."
fi
