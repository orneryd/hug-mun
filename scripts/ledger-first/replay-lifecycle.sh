#!/bin/bash
# Use a new absolute output directory and the prior private cache root.
set -eu
w=$(cd "$(dirname "$0")/../.." && pwd)
s=${SCRATCH_ROOT:-"$w/scratch"}
lab=${1:?Specify a fresh absolute output directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
umask 077
mkdir "$lab"
d="$w/scripts/ledger-first"
p=$(command -v python3)
prior="$s/temporal-assertions-v1"
last="$s/temporal-referents-v1"
hist="$s/temporal-history-v1"
prev="$s/temporal-independent-v1"
f="$s/ledger-first-2026-12-17"
b="$s/beam-full-2026-12-17"
o="$s/beam-temporal-v1"
archive="$w/notes/ai-generated"
n="$lab/notes/temporal-lifecycle"
base="$lab/base"
cn="$base/notes/temporal-compounds"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir -p "$n" "$cn" "$LEAN_PATH" "$base/build"
for x in temporal-assertions temporal-independent temporal-referents temporal-provenance
do
  ln -s "$archive/$x" "$base/notes/$x"
  ln -s "$archive/$x" "$lab/notes/$x"
done
ln -s "$archive/temporal-compounds" "$lab/notes/temporal-compounds"
cp "$archive/temporal-compounds"/{inputs.json,labels.csv} "$cn/"
cp "$archive/temporal-lifecycle"/{schedule.json,schedule.csv,roles.json,roles.csv,context-inputs.json,context-labels.csv} "$n/"
for x in partial pairgate joint lead neighbor axes semantic attributes assertion-walk history-gate recheck support provenance voice compound lifecycle
do
  sh "$w/evidence/identity/check-$x.sh"
done
cp "$LEAN_PATH"/{history-gate.txt,compound.txt} "$base/build/"
"$p" "$d/lifecycle_controls.py" predict "$n" "$lab"
"$p" "$d/lifecycle_controls.py" score "$n" "$lab"
"$p" "$d/compound_controls.py" predict "$cn" "$base"
"$p" "$d/compound_controls.py" score "$cn" "$base"
"$p" "$d/compound_ingest.py" "$f" "$prior" "$base" "$cn"
"$p" "$d/lifecycle_ingest.py" "$f" "$prior" "$lab" "$n"
"$p" "$d/history_trial.py" ingest "$f" "$prior" "$base" "$cn"
"$p" "$d/history_trial.py" run "$prior" "$prev" "$base" "$cn"
cmp "$base/decisions.csv" "$hist/decisions.csv"
cmp "$base/inventory.csv" "$hist/inventory.csv"
"$p" "$d/compound_trial.py" search "$prior" "$prev" "$base" "$cn"
"$p" "$d/compound_trial.py" grade "$base" "$prev" "$last" "$b" "$o" "$cn"
"$p" "$d/compound_transfer.py" "$prior" "$cn"
"$p" "$d/lifecycle_trial.py" search "$prev" "$lab" "$n"
"$p" "$d/lifecycle_trial.py" grade "$b" "$lab" "$n"
"$p" "$d/lifecycle_trial.py" transfer "$lab" "$n"
cd "$d"
"$p" -m unittest test_lifecycle test_compound_actions test_provenance test_support_paths test_history_records test_referents test_assertion_walk test_independent test_attributes test_semantic test_premise test_requests test_partial test_fields test_competing test_neighbor test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial
for x in clock-results.csv role-results.csv context-results.csv followups.csv graph.json lifecycle.txt inventory.csv checksums.csv scores.csv selected.csv transfer.csv
do
  cmp "$n/$x" "$archive/temporal-lifecycle/$x"
done
echo "Replay matched all 11 study outputs."
