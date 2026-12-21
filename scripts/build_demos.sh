#!/usr/bin/env bash
# Build the notebooks as a JupyterLite site (Python runs in the browser via Pyodide),
# under book/demos/, after mdbook has built book/.
# Run from the repo root:  scripts/build_demos.sh
set -euo pipefail

stage_dir=_build/demo-contents
out=book/demos

# Stage only the notebooks, keeping one folder per stage, so the site ships no other source.
rm -rf "$stage_dir" && mkdir -p "$stage_dir"
find implementations -name '*.ipynb' | while read -r nb; do
  dest="$stage_dir/$(basename "$(dirname "$nb")")"
  mkdir -p "$dest" && cp "$nb" "$dest/"
done

rm -rf "$out"
uv run jupyter lite build --contents "$stage_dir" --output-dir "$out"
echo "Built JupyterLite demos in $out/ ($(find "$stage_dir" -name '*.ipynb' | wc -l) notebook(s))"
