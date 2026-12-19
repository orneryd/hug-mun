#!/bin/bash
# Pass the previous full nominal study to reuse its private, frozen inputs.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/output"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
notes="$w/notes/ai-generated"
n="$notes/temporal-action-dates"
prior=${2:-"$lab/prior"}
base="$prior/prior/prior/prior/prior/prior/old/base"
unset ALLOW_LUNA PYTHONOPTIMIZE
if [ -z "${2:-}" ]; then
    bash "$d/replay-nominals.sh" "$prior"
fi
diff -r "$notes/temporal-nominals/results" "$prior/output"
export LEAN_PATH="$base/build" PYTHONPATH="$d"
sh "$w/evidence/identity/check-action-date.sh"
cmp "$LEAN_PATH/action-date.txt" "$n/action-date.txt"
(cd "$d"; python3 -m unittest -v test_action_date)
python3 "$d/action_date.py" "$prior/output" "$s/temporal-independent-v1/split/packets.json" "$lab/output"
diff -r "$n/results" "$lab/output"
# No proposal writes an answer. Score the same choices in a disposable directory.
mkdir "$lab/rescore" "$lab/rescore/output"
ln -s "$prior/control" "$lab/rescore/control"
cp "$prior/output/frozen.csv" "$lab/rescore/output/"
while IFS=, read -r file digest; do
    if [ "$file" != file ]; then cp "$prior/output/$file" "$lab/rescore/output/"; fi
done < "$prior/output/frozen.csv"
python3 "$d/nominal_score.py" "$s/beam-full-2026-12-17" "$notes/temporal-agreement" "$base" "$lab/rescore"
diff -r "$prior/output" "$lab/rescore/output"
echo "Matched routing, both rubric views and fictional reports."
