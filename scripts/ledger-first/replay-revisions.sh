#!/bin/bash
# Full offline replay or reuse the output of replay-participants.sh.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/output"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-revisions"
pt="$notes/temporal-participants"
gn="$notes/temporal-agreement"
prior=${2:-"$lab/prior"}
base="$prior/prior/prior/prior/old/base"
unset ALLOW_LUNA PYTHONOPTIMIZE
if [ -z "${2:-}" ]; then
    bash "$d/replay-participants.sh" "$prior"
else
    echo "Reusing supplied participant study"
    cmp "$pt/explicit/frozen.csv" "$prior/explicit/output/frozen.csv"
fi
export LEAN_PATH="$base/build" PYTHONPATH="$d" REVISION_LAB="$lab"
ln -s "$base/ledgerprobe" "$lab/ledgerprobe"
sh "$w/evidence/identity/check-schedule-revision.sh"
cmp "$LEAN_PATH/schedule-revision.txt" "$n/schedule-revision.txt"
(cd "$d"; python3 -m unittest -v test_revision_rules)
python3 "$d/revision_trial.py" "$base" "$notes/temporal-specialists" \
    "$s/temporal-independent-v1" "$gn" "$notes/temporal-query-intent" \
    "$notes/temporal-event-evidence" "$pt" "$lab"
cmp "$n/results/frozen.csv" "$lab/output/frozen.csv"
python3 "$d/revision_score.py" "$s/beam-full-2026-12-17" "$gn" "$base" "$pt" "$lab"
diff -r "$n/results" "$lab/output"
echo "Matched revision decisions, both rubric views and fictional reports."
python3 "$d/revision_boundary.py" "$base" "$lab/boundary.csv"
cmp "$n/boundary.csv" "$lab/boundary.csv"
echo "Matched exploratory title boundary audit."
