#!/bin/bash
# Offline only. Recompute temporal links and decisions from recorded Luna outputs.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
s=${SCRATCH_ROOT:-"$w/scratch"}
lab=${1:?Supply a new absolute output directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab"
d="$w/scripts/ledger-first"
p=$(command -v python3)
prior="$s/temporal-assertions-v1"
prev="$s/temporal-independent-v1"
b="$s/beam-full-2026-12-17"
att="$s/temporal-attachments-v1"
part="$s/temporal-partials-v2"
f="$s/ledger-first-2026-12-17"
pn="$w/notes/ai-generated/temporal-partials"
an="$w/notes/ai-generated/temporal-attachments"
hints="$s/temporal-hints-v1"
hn="$w/notes/ai-generated/temporal-hints"
rn="$w/notes/ai-generated/temporal-roles"
gn="$w/notes/ai-generated/temporal-agreement"
n="$w/notes/ai-generated/temporal-joint-roles"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
unset PYTHONOPTIMIZE ALLOW_LUNA
mkdir "$lab/output" "$LEAN_PATH" "$lab/literal" "$lab/literal/output"
sh "$w/evidence/identity/check-optional-hints.sh"
sh "$w/evidence/identity/check-time-role.sh"
sh "$w/evidence/identity/check-joint-time.sh"
cmp "$LEAN_PATH/joint-time.txt" "$n/joint-time.txt"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
(cd "$d"; "$p" -m unittest test_group_dates test_time_role test_agreement test_hints test_attach)
"$p" "$w/scripts/beam-full/test_temporal_overlay.py" "$b" "$lab/corrected"
ln -s ../corrected "$lab/literal/corrected"
ln -s ../ledgerprobe "$lab/literal/ledgerprobe"
for mode in numbered literal
do
  (
    if [ "$mode" = literal ]; then lab="$lab/literal"; fi
    cp "$n/$mode"/predictions/*.csv "$lab/"
    "$p" "$d/group_dates.py" replay "$mode" "$f" "$prior" "$part" "$pn" "$an" "$rn" "$lab"
    "$p" "$d/group_panel.py" replay "$mode" "$f" "$prior" "$part" "$pn" "$an" "$rn" "$hints" "$att" "$prev" "$lab"
    "$p" "$d/group_dispatch.py" replay "$mode" "$gn" "$lab"
    "$p" "$d/hint_guard.py" "$part" "$prev" "$lab" "$lab/output"
    "$p" "$d/hint_duration.py" "$b" "$lab/corrected" "$lab" "$lab/output"
    "$p" "$d/role_score.py" "$b" "$hn" "$lab"
    "$p" "$d/role_ceiling.py" "$b" "$lab"
  )
done
"$p" "$d/group_compare.py" "$rn" "$lab"
for mode in numbered literal
do
  here="$lab"
  if [ "$mode" = literal ]; then here="$lab/literal"; fi
  for x in "$n/$mode"/*.csv; do cmp "$x" "$here/output/$(basename "$x")"; done
done
echo "Both BEAM variants, fictional dispatch and paired results match."
