#!/bin/bash
# Full offline reproduction or reuse a replay-revisions.sh workspace.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/output"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-nominals"
prior=${2:-"$lab/prior"}
base="$prior/prior/prior/prior/prior/old/base"
unset ALLOW_LUNA PYTHONOPTIMIZE
if [ -z "${2:-}" ]; then
    bash "$d/replay-revisions.sh" "$prior"
else
    echo "Reusing supplied revision replay"
    diff -r "$notes/temporal-revisions/results" "$prior/output"
fi
export LEAN_PATH="$base/build" PYTHONPATH="$d"
ln -s "$base/ledgerprobe" "$lab/ledgerprobe"
sh "$w/evidence/identity/check-nominal-plan.sh"
cmp "$LEAN_PATH/nominal-plan.txt" "$n/nominal-plan.txt"
(cd "$d"; python3 -m unittest -v test_nominal_plan)
python3 "$d/nominal_trial.py" "$base" "$s/temporal-independent-v1" "$notes" "$lab"
cmp "$n/results/frozen.csv" "$lab/output/frozen.csv"
python3 "$d/nominal_score.py" "$s/beam-full-2026-12-17" "$notes/temporal-agreement" "$base" "$lab"
diff -r "$n/results" "$lab/output"
echo "Matched implicit schedules, both rubric views and fictional reports."
