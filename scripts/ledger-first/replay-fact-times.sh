#!/bin/bash
# Reproduce the controls and then both versions of the typed verifier offline.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Use a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-fact-times"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
if [ "${2:-}" = "--resume-stages" ]; then
    for f in "$notes/temporal-stages/results/"*.csv; do cmp "$f" "$lab/prior/output/${f##*/}"; done
else
    mkdir "$lab" "$lab/output" "$lab/build"
    bash "$d/replay-stages.sh" "$lab/prior"
fi
sh "$w/evidence/identity/check-fact-times.sh"
cmp "$LEAN_PATH/fact-times.txt" "$n/fact-times.txt"
(cd "$lab"; python3 -m unittest -v test_fact_times)
mkdir "$lab/amended" "$lab/amended/output"
for batch in results amended; do
    if [ "$batch" = results ]; then
        target="$lab"
        set -- --primary
    else
        target="$lab/amended"
        set --
    fi
    for task in trial score audit; do
        python3 "$d/fact_times_${task}.py" "$s" "$notes" "$target" "$lab/prior" "$@"
    done
    for f in "$target/output/"*.csv; do
        ref="$n/$batch/${f##*/}"
        if [ ! -f "$ref" ]; then ref="$n/results/${f##*/}"; fi
        if [ ! -f "$ref" ]; then ref="$lab/prior/output/${f##*/}"; fi
        cmp "$ref" "$f"
    done
    for f in "$n/results/"*.csv; do test -f "$target/output/${f##*/}"; done
done
echo "Matched typed decisions, historical snapshots, both rubric views, fictional clocks and constructed contrasts."
