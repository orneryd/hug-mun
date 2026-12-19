#!/bin/bash
# Offline. A completed linked-actions directory may be supplied for the first step.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/output"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-parallel"
prior=${2:-"$lab/prior"}
base="$prior/prior/prior/prior/prior/prior/prior/prior/old/base"
unset ALLOW_LUNA PYTHONOPTIMIZE
if [ -z "${2:-}" ]; then
    bash "$d/replay-linked-actions.sh" "$prior"
fi
diff -r "$notes/temporal-actions/results" "$prior/output"
export LEAN_PATH="$base/build" PYTHONPATH="$d"
sh "$w/evidence/identity/check-parallel-search.sh"
cmp "$LEAN_PATH/parallel-search.txt" "$n/parallel-search.txt"
sh "$w/evidence/identity/check-endpoints.sh"
cmp "$LEAN_PATH/endpoints-axioms.txt" "$notes/temporal-independent/endpoints-axioms.txt"
(cd "$d"; python3 -m unittest -v test_parallel_search)
python3 "$d/parallel_search.py" "$s" "$notes" "$lab"
python3 "$d/parallel_trial.py" "$s" "$notes" "$base" "$lab"
cmp "$n/results/frozen.csv" "$lab/output/frozen.csv"
python3 "$d/parallel_score.py" "$s" "$notes" "$base" "$lab/output"
python3 "$d/parallel_audit.py" "$s" "$lab/output"
python3 "$d/parallel_fields.py" "$s" "$lab/output"
diff -r "$n/results" "$lab/output"
echo "Matched all parallel retrieval, gate, rubric, audit and fictional results."
