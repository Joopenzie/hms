#!/usr/bin/env bash
# Build docs/report/report.pdf from report.md with pandoc + XeLaTeX (#21).
# Uses the official pandoc/latex image, pinned by digest (pandoc 3.14, TeX Live
# 2026), so the build does not depend on a local TeX installation.
#
# usage: bash scripts/build_report.sh
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
IMAGE="pandoc/latex@sha256:8077a199a829a05e19b61a0de7e447eb797e2edbec925412dfc9694d1aaeb4dd"
# Git Bash on Windows rewrites /data-style paths; MSYS_NO_PATHCONV keeps them.
MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd):/data" -w /data/docs/report "$IMAGE" \
  report.md \
  --lua-filter=latex-symbols.lua \
  --pdf-engine=xelatex \
  -V tables=true \
  -o report.pdf
echo "built docs/report/report.pdf ($(wc -c < docs/report/report.pdf) bytes)"
