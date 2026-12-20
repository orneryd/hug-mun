#!/bin/bash
# Offline only. Optionally reuse a verified previous replay.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Use a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-comparable"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
mkdir "$lab" "$lab/output" "$lab/build"
prior=${2:-"$lab/prior"}
if [ "$#" -eq 1 ]; then
    bash "$d/replay-contradiction.sh" "$prior"
fi
for f in "$notes/temporal-contradiction/results/"*.csv; do
    cmp "$f" "$prior/output/${f##*/}"
done
cmp "$prior/prior/prior/protected/output/retrieval.csv" "$notes/temporal-requery/protected/retrieval.csv"
for spec in fact-times qualified contradiction comparable; do
    sh "$w/evidence/identity/check-$spec.sh"
done
cmp "$LEAN_PATH/comparable.txt" "$n/comparable.txt"
cmp "$LEAN_PATH/report-choice.txt" "$notes/temporal-contradiction/report-choice.txt"
cmp "$LEAN_PATH/qualified.txt" "$notes/temporal-qualified/qualified-final.txt"
cmp "$LEAN_PATH/fact-times.txt" "$notes/temporal-fact-times/fact-times.txt"
(cd "$lab"; python3 -m unittest -v test_comparable)
for task in trial score audit; do
    python3 "$d/comparable_${task}.py" "$s" "$notes" "$lab" "$prior"
done
cmp "$prior/output/vehicles.csv" "$lab/output/vehicles.csv"
for f in "$n/results/"*.csv; do
    cmp "$f" "$lab/output/${f##*/}"
done
for f in "$lab/output/"*.csv; do
    if [ "${f##*/}" != vehicles.csv ]; then test -f "$n/results/${f##*/}"; fi
done
echo "Matched all comparable identity outputs and both rubric views."
