#!/bin/bash
# Offline. Rebuild the previous evidence and ensure the answer policy cannot mutate it.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
lab=${1:?Provide an unused absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab" "$lab/output"
d="$w/scripts/ledger-first"
s=${SCRATCH_ROOT:-"$w/scratch"}
prev="$s/temporal-independent-v1"
b="$s/beam-full-2026-12-17"
n="$w/notes/ai-generated/temporal-answer-gate"
sn="$w/notes/ai-generated/temporal-specialists"
gn="$w/notes/ai-generated/temporal-agreement"
an="$w/notes/ai-generated/temporal-attachments"
rn="$w/notes/ai-generated/temporal-roles"
p=$(command -v python3)
unset ALLOW_LUNA PYTHONOPTIMIZE
bash "$d/replay-specialists.sh" "$lab/base"
export LEAN_PATH="$lab/base/build" PYTHONPATH="$d" ANSWER_LAB="$lab"
ln -s base/ledgerprobe "$lab/ledgerprobe"
sh "$w/evidence/identity/check-answer-gate.sh"
cmp "$LEAN_PATH/answer-gate.txt" "$n/answer-gate.txt"
(cd "$d"; "$p" -m unittest -v test_answer_gate)
"$p" "$d/answer_trial.py" "$lab/base" "$sn" "$prev" "$gn" "$lab"
cmp "$lab/output/frozen.csv" "$n/results/frozen.csv"
"$p" "$d/answer_score.py" "$b" "$gn" "$lab/base" "$lab/output"
"$p" "$d/answer_audit.py" "$lab/base" "$lab/output" "$an" "$rn"
for path in "$n/results"/*.csv; do cmp "$path" "$lab/output/$(basename "$path")"; done
echo "Both rubric views, passage policies and fictional routes match."
