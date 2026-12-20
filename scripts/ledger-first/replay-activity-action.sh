#!/bin/bash
# Replay the sealed field cache offline. No model or embedding requests.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-activity-action"
lab=${1:?Use a new absolute directory}
cache=${2:?Path to the private vector cache}
case "$lab" in /*) ;; *) exit 2 ;; esac
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY PAPER_EMBED_URL
export PYTHONPATH="$d" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir "$lab" "$lab/output" "$lab/build"
base=${3:-"$lab/base"}
if [ "$#" -eq 2 ]; then
    bash "$d/replay-origin-intersection.sh" "$base"
fi
for f in "$notes/temporal-origin-intersection/results/"*.csv; do
    cmp "$f" "$base/output/${f##*/}"
done
export LEAN_PATH="$lab/build"
sh "$w/evidence/identity/check-activity-action.sh"
cmp "$LEAN_PATH/activity-action.txt" "$n/activity-action.txt"
export LEAN_PATH="$lab/build:$base/build"
(cd "$lab"; python3 -m unittest -v test_activity_action)
python3 "$d/activity_vectors.py" "$s" "$notes" "$lab/output" "$base" "$cache"
python3 "$d/activity_trial.py" "$s" "$notes" "$lab" "$base"
python3 "$d/activity_score.py" "$s" "$notes" "$lab" "$base" "$cache"
python3 "$d/activity_overlap.py" "$s" "$notes" "$lab" "$base"
for f in "$n/results/"*.csv; do
    cmp "$f" "$lab/output/${f##*/}"
done
for f in "$lab/output/"*.csv; do
    case "${f##*/}" in
        distinct.csv) cmp "$f" "$notes/temporal-origin-intersection/early/distinct.csv" ;;
        *) test -f "$n/results/${f##*/}" || cmp "$f" "$base/output/${f##*/}" ;;
    esac
done
echo "Matched activity and action decisions, both BEAM views, vector rankings and fictional reports."
