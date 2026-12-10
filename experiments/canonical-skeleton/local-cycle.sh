#!/usr/bin/env bash
set -eu
root="$(git rev-parse --show-toplevel)"
branch="$(git branch --show-current)"
expected='experiment/canonical-skeleton-local-v1'
if [ "$branch" != "$expected" ]; then
  printf 'local-cycle: wrong branch; expected %s\n' "$expected" >&2
  exit 2
fi
if ! git diff --quiet || ! git diff --cached --quiet; then
  printf 'local-cycle: working tree has tracked changes\n' >&2
  exit 2
fi
publish=0
args=()
for arg in "$@"; do
  if [ "$arg" = '--publish' ]; then publish=1; else args+=("$arg"); fi
done
source_dir="$root/experiments/canonical-skeleton"
output="$root/.ci-work/skeleton-run"
mkdir -p "$output"
exit_status=0
python "$source_dir/engine.py" run --out "$output" "${args[@]}" || exit_status=$?
if [ ! -f "$output/report.json" ]; then
  printf 'local-cycle: no report produced\n' >&2
  exit 2
fi
if [ "$publish" = 1 ]; then
  mkdir -p "$source_dir/results/latest"
  cp "$output/report.json" "$source_dir/results/latest/report.json"
  if [ -f "$output/provisional.svg" ]; then
    cp "$output/provisional.svg" "$source_dir/results/latest/provisional.svg"
  else
    rm -f "$source_dir/results/latest/provisional.svg"
  fi
  git add -A -- "$source_dir/results/latest"
  if ! git diff --cached --quiet; then
    git commit -m "Record isolated skeleton experiment result"
    git push origin "$expected"
  fi
fi
exit "$exit_status"
