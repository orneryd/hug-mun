#!/bin/bash
# Rebuild from archived readings or supply a verified origin-intersection replay.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-clarification"
lab=${1:?Use a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export PYTHONPATH="$d"
mkdir "$lab" "$lab/output" "$lab/build"
prior=${2:-"$lab/prior"}
if [ "$#" -eq 1 ]; then
    bash "$d/replay-origin-intersection.sh" "$prior"
fi
for f in "$notes/temporal-origin-intersection/results/"*.csv; do
    cmp "$f" "$prior/output/${f##*/}"
done
export LEAN_PATH="$lab/build"
sh "$w/evidence/identity/check-clarification.sh"
cmp "$LEAN_PATH/clarification.txt" "$n/clarification.txt"
export LEAN_PATH="$lab/build:$prior/build"
(cd "$lab"; python3 -m unittest -v test_clarification)
for task in trial score; do
    python3 "$d/clarification_${task}.py" "$s" "$notes" "$lab" "$prior"
done
for f in "$n/results/"*.csv; do
    cmp "$f" "$lab/output/${f##*/}"
done
for f in "$lab/output/"*.csv; do
    case "${f##*/}" in
        distinct.csv) cmp "$f" "$notes/temporal-origin-intersection/early/distinct.csv" ;;
        *) test -f "$n/results/${f##*/}" || cmp "$f" "$prior/output/${f##*/}" ;;
    esac
done
echo "Matched same-speaker checks, both rubric views and fictional reports."
