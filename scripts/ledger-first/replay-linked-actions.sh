#!/bin/bash
# Offline replay. Optionally reuse a completed action-date replay.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/output" "$lab/initial" "$lab/literal"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-actions"
prior=${2:-"$lab/prior"}
base="$prior/prior/prior/prior/prior/prior/prior/old/base"
prev="$s/temporal-independent-v1"
unset ALLOW_LUNA PYTHONOPTIMIZE
if [ -z "${2:-}" ]; then
    bash "$d/replay-action-date.sh" "$prior"
fi
diff -r "$notes/temporal-action-dates/results" "$prior/output"
diff -r "$notes/temporal-nominals/results" "$prior/prior/output"
export LEAN_PATH="$base/build" PYTHONPATH="$d"
ln -s "$base/ledgerprobe" "$lab/ledgerprobe"
sh "$w/evidence/identity/check-linked-action.sh"
cmp "$LEAN_PATH/linked-action.txt" "$n/linked-action.txt"
(cd "$d"; python3 -m unittest -v test_linked_actions)
python3 "$d/question_audit.py" "$prev/split/packets.json" "$n" "$lab/initial"
python3 "$d/question_audit.py" "$prev/split/packets.json" "$n" "$lab/literal" literal.csv
cmp "$n/referents.csv" "$lab/initial/referents.csv"
cmp "$n/literal-referents.csv" "$lab/literal/referents.csv"
python3 "$d/question_review.py" "$n" "$lab"
python3 "$d/linked_trial.py" "$base" "$prev" "$notes" "$prior/prior" "$lab"
cmp "$n/results/frozen.csv" "$lab/output/frozen.csv"
python3 "$d/linked_score.py" "$s/beam-full-2026-12-17" "$notes/temporal-agreement" "$base" "$lab/output"
diff -r "$n/results" "$lab/output"
echo "Matched both Luna readings, all graph rankings, BEAM rubric views and synthetic reports."
