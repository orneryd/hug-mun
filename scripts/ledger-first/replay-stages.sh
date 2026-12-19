#!/bin/bash
# Isolated offline reproduction using the prior private snapshots.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Use an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/output"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-stages"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/prior/build" PYTHONPATH="$d"
bash "$d/replay-bindings.sh" "$lab/prior"
sh "$w/evidence/identity/check-stages.sh"
cmp "$n/stages.txt" "$LEAN_PATH/stages.txt"
(cd "$lab"; python3 -m unittest -v test_stages)
python3 "$d/stage_trial.py" "$s" "$notes" "$lab" "$lab/prior"
python3 "$d/stage_score.py" "$s" "$notes" "$lab" "$lab/prior"
cmp "$lab/output/vehicles.csv" "$notes/temporal-bindings/results/vehicles.csv"
for f in "$n/results/"*.csv; do cmp "$f" "$lab/output/${f##*/}"; done
echo "Matched stage ranking, sensitivity, both rubrics and fictional clock outputs."
