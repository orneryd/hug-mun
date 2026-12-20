#!/bin/bash
# Offline comparison using the sealed extraction tables. The optional second
# argument reuses the previous identity study's verified replay.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Use a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-claim-links"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
mkdir "$lab" "$lab/output" "$lab/build"
prior=${2:-"$lab/prior"}
if [ "$#" -eq 1 ]; then
    bash "$d/replay-comparable.sh" "$prior"
fi
for f in "$notes/temporal-comparable/results/"*.csv; do
    cmp "$f" "$prior/output/${f##*/}"
done
cmp "$prior/prior/prior/prior/protected/output/retrieval.csv" "$notes/temporal-requery/protected/retrieval.csv"
for spec in fact-times qualified contradiction claim-links; do
    sh "$w/evidence/identity/check-$spec.sh"
done
cmp "$LEAN_PATH/claim-links.txt" "$n/claim-links.txt"
cmp "$LEAN_PATH/plate-word.txt" "$n/plate-word.txt"
cmp "$LEAN_PATH/report-choice.txt" "$notes/temporal-contradiction/report-choice.txt"
cmp "$LEAN_PATH/qualified.txt" "$notes/temporal-qualified/qualified-final.txt"
cmp "$LEAN_PATH/fact-times.txt" "$notes/temporal-fact-times/fact-times.txt"
(cd "$lab"; python3 -m unittest -v test_claim_links)
python3 "$d/claim_links_fragments.py" "$s" "$notes" "$lab"
for task in trial score audit; do
    python3 "$d/claim_links_${task}.py" "$s" "$notes" "$lab" "$prior"
done
cmp "$prior/output/vehicles.csv" "$lab/output/vehicles.csv"
for folder in output fragment; do
    ref="$n/fragment"
    if [ "$folder" = output ]; then ref="$n/results"; fi
    for f in "$ref/"*.csv; do cmp "$f" "$lab/$folder/${f##*/}"; done
    for f in "$lab/$folder/"*.csv; do
        if [ "${f##*/}" != vehicles.csv ]; then test -f "$ref/${f##*/}"; fi
    done
done
echo "Matched all claims, both calendar views and both fictional comparisons."
