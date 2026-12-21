#!/usr/bin/env bash
# Run the code of every Livebook as a plain Elixir script, to check that it evaluates.
# The controls render nowhere outside Livebook; the code above them runs for real.
# Run from anywhere:  scripts/run_livebooks.sh
set -euo pipefail

cd "$(dirname "$0")/.."
script=$(mktemp --suffix=.exs)
trap 'rm -f "$script"' EXIT

for livebook in implementations/stage*/*.livemd; do
  echo "== $livebook"
  awk '/^```elixir$/ { code = 1; next } /^```$/ { code = 0 } code' "$livebook" >"$script"
  elixir "$script"
done
