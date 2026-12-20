#!/bin/bash
# Only cached private inputs. Optional second argument is a verified prior replay.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Use a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-contradiction"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
mkdir "$lab" "$lab/output" "$lab/build"
prior=${2:-"$lab/prior"}
if [ "$#" -eq 1 ]; then
    bash "$d/replay-reconsider.sh" "$prior"
fi
for stage in results guarded; do
    root="$prior/output"
    if [ "$stage" = guarded ]; then root="$prior/guarded/output"; fi
    for f in "$notes/temporal-reconsider/$stage/"*.csv; do
        cmp "$f" "$root/${f##*/}"
    done
done
cmp "$prior/guarded/output/sightings.csv" "$notes/temporal-reconsider/results/sightings.csv"
cmp "$prior/prior/protected/output/retrieval.csv" "$notes/temporal-requery/protected/retrieval.csv"
for spec in fact-times qualified contradiction; do
    sh "$w/evidence/identity/check-$spec.sh"
done
cmp "$LEAN_PATH/contradiction.txt" "$n/contradiction.txt"
cmp "$LEAN_PATH/report-choice.txt" "$n/report-choice.txt"
cmp "$LEAN_PATH/qualified.txt" "$notes/temporal-qualified/qualified-final.txt"
cmp "$LEAN_PATH/fact-times.txt" "$notes/temporal-fact-times/fact-times.txt"
(cd "$lab"; python3 -m unittest -v test_contradiction)
for task in trial score audit; do
    python3 "$d/contradiction_${task}.py" "$s" "$notes" "$lab" "$prior"
done
cmp "$prior/output/vehicles.csv" "$lab/output/vehicles.csv"
for f in "$n/results/"*.csv; do
    cmp "$f" "$lab/output/${f##*/}"
done
for f in "$lab/output/"*.csv; do
    if [ "${f##*/}" != vehicles.csv ]; then test -f "$n/results/${f##*/}"; fi
done
echo "Matched sealed decisions, both rubrics, report policies and coverage audit."
