#!/usr/bin/env bash
# Export every demo to static HTML under _site/ and write an index page.
# Run from the repo root:  scripts/build_site.sh
set -euo pipefail

out=_site
rm -rf "$out" && mkdir -p "$out"

entries=""
for demo in implementations/*/demo.py; do
  stage=$(basename "$(dirname "$demo")")
  uv run marimo export html "$demo" -o "$out/$stage.html"
  title=$(echo "$stage" | sed -E 's/^stage([0-9]+)_/Stage \1 — /; s/_/ /g')
  entries="$entries<li><a href=\"$stage.html\">$title</a></li>"
done

cat > "$out/index.html" <<HTML
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Waveguide demos</title>
<style>body{font-family:system-ui,sans-serif;max-width:40rem;margin:3rem auto;padding:0 1rem;line-height:1.5}</style>
</head>
<body>
<h1>Waveguide</h1>
<p>Interactive demos for the signals (ENS 211) and wireless communications (TE 412 / EE 413) curriculum.
Source and curriculum: <a href="https://github.com/muratcanozdemir/waveguide">GitHub</a>.</p>
<ul>$entries</ul>
</body>
</html>
HTML
echo "Built $(ls "$out"/*.html | wc -l) pages in $out/"
