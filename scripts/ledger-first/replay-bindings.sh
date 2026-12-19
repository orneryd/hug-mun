#!/bin/bash
# Offline. Private scratch inputs and pinned Lean must be available.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/build" "$lab/output" "$lab/extension" "$lab/extension/output"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-bindings"
unset ALLOW_LUNA PYTHONOPTIMIZE OPENAI_KEY OPENAI_API_KEY
export LEAN_PATH="$lab/build" PYTHONPATH="$d"
bash "$d/replay-reconstruction.sh" "$lab/prior"
sh "$w/evidence/identity/check-bindings.sh"
cmp "$LEAN_PATH/bindings.txt" "$n/bindings.txt"
(cd "$lab"; python3 -m unittest -v test_bindings)
python3 "$d/binding_trial.py" "$s" "$notes" "$lab" "$lab/prior"
cmp "$n/results/frozen.csv" "$lab/output/frozen.csv"
python3 "$d/binding_score.py" "$s" "$notes" "$lab" "$lab/prior"
diff -r "$n/results" "$lab/output"
ext="$lab/extension"
python3 "$d/binding_trial.py" "$s" "$notes" "$ext" "$lab/prior" --explore
cmp "$n/extension/frozen.csv" "$ext/output/frozen.csv"
python3 "$d/binding_score.py" "$s" "$notes" "$ext" "$lab/prior" --explore
for f in "$n/extension/"*.csv; do cmp "$f" "$ext/output/${f##*/}"; done
for f in vehicles candidates dispatch coverage audit; do cmp "$n/results/$f.csv" "$ext/output/$f.csv"; done
follow="$lab/follow"
mkdir "$follow" "$follow/output"
python3 "$d/binding_trial.py" "$s" "$notes" "$follow" "$lab/prior" --contractions
cmp "$n/contractions/frozen.csv" "$follow/output/frozen.csv"
python3 "$d/binding_score.py" "$s" "$notes" "$follow" "$lab/prior" --contractions
for f in "$n/contractions/"*.csv; do cmp "$f" "$follow/output/${f##*/}"; done
for f in vehicles dispatch calendar; do cmp "$ext/output/$f.csv" "$follow/output/$f.csv"; done
echo "Matched original, exploratory and contraction runs on both rubrics and fictional reports."
