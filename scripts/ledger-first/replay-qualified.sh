#!/bin/bash
# One fresh trial. Optionally reuse the verified prior build and its fixtures.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Use a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-qualified"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
mkdir "$lab" "$lab/output" "$lab/build"
prior=${2:-"$lab/prior"}
if [ "$#" -eq 1 ]; then
    bash "$d/replay-fact-times.sh" "$prior"
fi
for f in "$prior/amended/output/"*.csv; do
    ref="$notes/temporal-fact-times/amended/${f##*/}"
    if [ ! -f "$ref" ]; then ref="$notes/temporal-fact-times/results/${f##*/}"; fi
    if [ ! -f "$ref" ]; then ref="$prior/prior/output/${f##*/}"; fi
    cmp "$ref" "$f"
done
for spec in fact-times qualified; do
    sh "$w/evidence/identity/check-$spec.sh"
done
cmp "$LEAN_PATH/fact-times.txt" "$notes/temporal-fact-times/fact-times.txt"
cmp "$LEAN_PATH/qualified.txt" "$n/qualified-final.txt"
(cd "$lab"; python3 -m unittest -v test_qualified test_fact_times)
for task in trial score follow; do
    python3 "$d/qualified_${task}.py" "$s" "$notes" "$lab" "$prior"
done
for f in "$n/results/"*.csv; do cmp "$f" "$lab/output/${f##*/}"; done
for f in clocks delays vehicles dispatch lag; do
    cmp "$lab/output/$f.csv" "$prior/amended/output/$f.csv"
done
echo "Matched primary, exploratory and fictional results."
