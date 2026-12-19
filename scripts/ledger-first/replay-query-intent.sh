#!/bin/bash
# Use private snapshots. No new model requests.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
n="$w/notes/ai-generated/temporal-query-intent"
speech="$w/notes/ai-generated/temporal-speech"
sn="$w/notes/ai-generated/temporal-specialists"
gn="$w/notes/ai-generated/temporal-agreement"
base="$lab/prior/old/base"
unset ALLOW_LUNA PYTHONOPTIMIZE
bash "$d/replay-speech.sh" "$lab/prior"
export LEAN_PATH="$base/build" PYTHONPATH="$d"
sh "$w/evidence/identity/check-query-intent.sh"
cmp "$LEAN_PATH/query-intent.txt" "$n/query-intent.txt"
(cd "$d"; python3 -m unittest -v test_query_intent)
for policy in results exploratory; do
    script=query_intent_trial
    if [ "$policy" = exploratory ]; then script=query_planning; fi
    run="$lab/$policy"
    mkdir "$run" "$run/output"
    ln -s "$base/ledgerprobe" "$run/ledgerprobe"
    python3 "$d/$script.py" "$base" "$sn" "$s/temporal-independent-v1" "$gn" "$run"
    cmp "$n/$policy/frozen.csv" "$run/output/frozen.csv"
    python3 "$d/query_intent_score.py" "$s/beam-full-2026-12-17" "$gn" "$base" "$run/output" "$speech" "$n"
    if [ "$policy" = exploratory ]; then
        python3 "$d/query_intent_audit.py" "$s/beam-full-2026-12-17" "$base" "$s/temporal-independent-v1" "$run/output"
    fi
    for f in "$n/$policy"/*.csv; do
        cmp "$f" "$run/output/$(basename "$f")"
    done
    for f in roles.csv report-fields.csv routes.csv dispatch.csv tail/routes.csv tail/dispatch.csv; do
        cmp "$speech/results/$f" "$run/output/$f"
    done
done
echo "Matched both request policies, exploratory grammar, calendar views and fictional dispatch."
