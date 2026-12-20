#!/bin/bash
# Offline checks on the same context and archived model readings.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-stage-owner"
lab=${1:?Use a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export PYTHONPATH="$d"
mkdir "$lab" "$lab/output" "$lab/build"
base=${2:-"$lab/base"}
if [ "$#" -eq 1 ]; then
    bash "$d/replay-origin-intersection.sh" "$base"
fi
for f in "$notes/temporal-origin-intersection/results/"*.csv; do
    cmp "$f" "$base/output/${f##*/}"
done
export LEAN_PATH="$lab/build"
sh "$w/evidence/identity/check-stage-owner.sh"
cmp "$LEAN_PATH/stage-owner.txt" "$n/stage-owner.txt"
export LEAN_PATH="$lab/build:$base/build"
(cd "$lab"; python3 -m unittest -v test_stage_owner)
for task in trial score audit; do
    python3 "$d/stage_owner_${task}.py" "$s" "$notes" "$lab" "$base"
done
for f in "$n/results/"*.csv; do
    cmp "$f" "$lab/output/${f##*/}"
done
for f in "$lab/output/"*.csv; do
    case "${f##*/}" in
        distinct.csv) cmp "$f" "$notes/temporal-origin-intersection/early/distinct.csv" ;;
        *) test -f "$n/results/${f##*/}" || cmp "$f" "$base/output/${f##*/}" ;;
    esac
done
echo "Matched owner and stage decisions, both BEAM views and fictional reports."
