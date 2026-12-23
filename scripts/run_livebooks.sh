#!/usr/bin/env bash
# Run the code of every Livebook as a plain Elixir script, to check that it evaluates.
# The controls render nowhere outside Livebook, so scripts/livebook_harness.exs submits each form.
# Run from anywhere:  scripts/run_livebooks.sh
set -euo pipefail

cd "$(dirname "$0")/.."
script=$(mktemp --suffix=.exs)
trap 'rm -f "$script"' EXIT

for livebook in implementations/stage*/*.livemd; do
  echo "== $livebook"
  echo "Code.require_file(\"$PWD/scripts/livebook_harness.exs\")" >"$script"
  awk '/^```elixir$/ { code = 1; next } /^```$/ { code = 0 } code' "$livebook" |
    sed 's/Kino\.listen(/LivebookHarness.listen(/' >>"$script"
  elixir "$script"
done
