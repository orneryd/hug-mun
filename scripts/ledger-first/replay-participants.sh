#!/bin/bash
# Recompute from private snapshots or a previously replayed event study.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
n="$w/notes/ai-generated/temporal-participants"
sn="$w/notes/ai-generated/temporal-specialists"
gn="$w/notes/ai-generated/temporal-agreement"
qi="$w/notes/ai-generated/temporal-query-intent"
old="$w/notes/ai-generated/temporal-event-evidence"
prior=${2:-"$lab/prior"}
base="$prior/prior/prior/old/base"
unset ALLOW_LUNA PYTHONOPTIMIZE
if [ -z "${2:-}" ]; then
    bash "$d/replay-event-evidence.sh" "$prior"
else
    echo "Reusing the supplied event study"
    cmp "$old/folded/frozen.csv" "$prior/qualifiers/output/frozen.csv"
fi
export LEAN_PATH="$base/build" PYTHONPATH="$d"
sh "$w/evidence/identity/check-participant.sh"
cmp "$LEAN_PATH/participant.txt" "$n/participant.txt"
(cd "$d"; python3 -m unittest -v test_participant_roles)
for policy in results explicit; do
    script=participant_trial
    if [ "$policy" = explicit ]; then script=participant_sensitivity; fi
    run="$lab/$policy"
    mkdir "$run" "$run/output"
    ln -s "$base/ledgerprobe" "$run/ledgerprobe"
    python3 "$d/$script.py" "$base" "$sn" "$s/temporal-independent-v1" "$gn" "$qi" "$old" "$run"
    cmp "$n/$policy/frozen.csv" "$run/output/frozen.csv"
    python3 "$d/participant_score.py" "$s/beam-full-2026-12-17" "$gn" "$base" "$run/output"
    for f in "$run/output"/*.csv; do
        expected="$n/$policy/$(basename "$f")"
        if [ ! -f "$expected" ]; then expected="$n/results/$(basename "$f")"; fi
        cmp "$expected" "$f"
    done
    for f in "$n/$policy"/*.csv; do test -f "$run/output/$(basename "$f")"; done
done
python3 "$d/participant_trace.py" "$base" "$s/temporal-independent-v1" "$lab"
cmp "$lab/trace.csv" "$n/trace.csv"
echo "Matched participant edges, role decisions, both rubric views, sightings and revision trace."
