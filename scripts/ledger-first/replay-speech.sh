#!/bin/bash
# Offline only. Rebuild the previous experiment, then recompute classifications.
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
n="$w/notes/ai-generated/temporal-speech"
gate="$w/notes/ai-generated/temporal-answer-gate"
sn="$w/notes/ai-generated/temporal-specialists"
gn="$w/notes/ai-generated/temporal-agreement"
an="$w/notes/ai-generated/temporal-attachments"
rn="$w/notes/ai-generated/temporal-roles"
p=$(command -v python3)
unset ALLOW_LUNA PYTHONOPTIMIZE
bash "$d/replay-answer-gate.sh" "$lab/old"
export LEAN_PATH="$lab/old/base/build" PYTHONPATH="$d"
ln -s old/base/ledgerprobe "$lab/ledgerprobe"
sh "$w/evidence/identity/check-speech-role.sh"
cmp "$LEAN_PATH/speech-role.txt" "$n/speech-role.txt"
(cd "$d"; "$p" -m unittest -v test_speech_roles)
"$p" "$d/speech_trial.py" "$lab/old/base" "$sn" "$prev" "$gn" "$lab"
cmp "$n/results/frozen.csv" "$lab/output/frozen.csv"
"$p" "$d/speech_score.py" "$b" "$gn" "$lab/old/base" "$lab/output" "$gate" "$n" "$an" "$rn"
"$p" "$d/speech_calendar.py" "$b" "$lab/old/base" "$lab/output"
for f in "$n/results"/*.csv "$n/results"/tail/*.csv; do
  cmp "$f" "$lab/output/${f#"$n/results/"}"
done
echo "Matched primary decisions, rubric views, role review and fictional routes."
