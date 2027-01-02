#!/usr/bin/env bash
# Run a feedback loop several times and count its verdicts.
#
# Usage:
#   bash loop-runs.sh <runs> <command> [args...]
#
# A run is Red when the command exits non-zero, and Green when it exits 0.
# A command with pipes or redirects goes in as: bash -c '<command>'
#
# stdout: one result line
#   runs=<n> red=<n> green=<n> slowest_seconds=<n>
# stderr: the output of the last Red run, if there was one
#
# Exit 0: every run finished, whatever the verdicts.
# Exit 2: wrong usage (no count, a count that is not 1 or more, no command).
# Exit 3: the command could not be run (its exit code was 126 or 127), so no
#         verdict counts.
#
# Not interactive: the command's stdin is /dev/null. A human-in-the-loop script
# (hitl-loop.template.sh) reads the terminal, so run that one directly.

set -uo pipefail

usage() {
  printf 'error: usage: loop-runs.sh <runs> <command> [args...]\n'
  exit 2
}

[ "$#" -ge 2 ] || usage
runs="$1"
shift
case "$runs" in
  ''|*[!0-9]*) usage ;;
esac
runs=$((10#$runs))
[ "$runs" -ge 1 ] || usage

out="$(mktemp)"
last_red="$(mktemp)"
trap 'rm -f "$out" "$last_red"' EXIT

red=0
green=0
slowest=0
saw_red=0

for _ in $(seq 1 "$runs"); do
  start=$SECONDS
  "$@" >"$out" 2>&1 </dev/null
  code=$?
  if [ "$code" -eq 126 ] || [ "$code" -eq 127 ]; then
    cat "$out" >&2
    printf 'error: the command could not be run (exit %d)\n' "$code"
    exit 3
  elif [ "$code" -eq 0 ]; then
    green=$((green + 1))
  else
    red=$((red + 1))
    saw_red=1
    cp "$out" "$last_red"
  fi
  took=$((SECONDS - start))
  [ "$took" -gt "$slowest" ] && slowest=$took
done

if [ "$saw_red" -eq 1 ]; then
  {
    printf -- '--- output of the last Red run ---\n'
    cat "$last_red"
    printf -- '--- end ---\n'
  } >&2
fi

printf 'runs=%d red=%d green=%d slowest_seconds=%d\n' "$runs" "$red" "$green" "$slowest"
