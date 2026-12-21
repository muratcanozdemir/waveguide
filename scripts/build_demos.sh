#!/usr/bin/env bash
# Export every marimo demo to static HTML under book/demos/, after mdbook has built book/.
# Run from the repo root:  scripts/build_demos.sh
set -euo pipefail

out=book/demos
mkdir -p "$out"
for demo in implementations/*/demo.py; do
  stage=$(basename "$(dirname "$demo")")
  uv run marimo export html "$demo" -o "$out/$stage.html"
done
echo "Exported $(ls "$out"/*.html | wc -l) demo(s) to $out/"
