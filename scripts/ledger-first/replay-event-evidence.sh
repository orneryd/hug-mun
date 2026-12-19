#!/bin/bash
# Offline only. Start in an unused location, with the pinned tools on PATH.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
n="$w/notes/ai-generated/temporal-event-evidence"
sn="$w/notes/ai-generated/temporal-specialists"
gn="$w/notes/ai-generated/temporal-agreement"
qi="$w/notes/ai-generated/temporal-query-intent"
prior=${2:-"$lab/prior"}
base="$prior/prior/old/base"
unset ALLOW_LUNA PYTHONOPTIMIZE
if [ -z "${2:-}" ]; then
    bash "$d/replay-query-intent.sh" "$prior"
else
    echo "Using supplied query-intent replay at $prior"
    cmp "$qi/exploratory/frozen.csv" "$prior/exploratory/output/frozen.csv"
fi
export LEAN_PATH="$base/build" PYTHONPATH="$d"
sh "$w/evidence/identity/check-event-evidence.sh"
cmp "$LEAN_PATH/event-evidence.txt" "$n/event-evidence.txt"
(cd "$d"; python3 -m unittest -v test_event_evidence)
sh "$w/evidence/identity/check-event-origin.sh"
cmp "$LEAN_PATH/event-origin.txt" "$n/event-origin.txt"
for policy in results folded qualifiers; do
    script=event_trial
    if [ "$policy" = folded ]; then script=event_spelling; fi
    if [ "$policy" = qualifiers ]; then script=event_qualifiers; fi
    run="$lab/$policy"
    mkdir "$run" "$run/output"
    ln -s "$base/ledgerprobe" "$run/ledgerprobe"
    python3 "$d/$script.py" "$base" "$sn" "$s/temporal-independent-v1" "$gn" "$qi" "$run"
    if [ "$policy" = qualifiers ]; then
        cmp "$run/output/stress.csv" "$n/stress-qualified.csv"
        policy=folded
    fi
    cmp "$n/$policy/frozen.csv" "$run/output/frozen.csv"
    python3 "$d/event_score.py" "$s/beam-full-2026-12-17" "$gn" "$base" "$qi" "$run/output"
    for f in "$run/output"/*.csv; do
        if [ "$(basename "$f")" = stress.csv ]; then continue; fi
        expected="$n/$policy/$(basename "$f")"
        if [ ! -f "$expected" ]; then expected="$n/results/$(basename "$f")"; fi
        cmp "$expected" "$f"
    done
    for f in "$n/$policy"/*.csv; do test -f "$run/output/$(basename "$f")"; done
done
python3 "$d/event_stress.py" "$gn" "$base" "$lab/results/output"
cmp "$lab/results/output/stress.csv" "$n/stress.csv"
echo "Matched event graphs, decisions, diagnostics, both BEAM views and fictional reports."
