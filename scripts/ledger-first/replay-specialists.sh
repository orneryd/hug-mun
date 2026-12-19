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
jn="$w/notes/ai-generated/temporal-joint-roles"
n="$w/notes/ai-generated/temporal-specialists"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
unset PYTHONOPTIMIZE ALLOW_LUNA
mkdir "$lab/output" "$LEAN_PATH" "$lab/multi" "$lab/multi/output"
sh "$w/evidence/identity/check-optional-hints.sh"
sh "$w/evidence/identity/check-time-role.sh"
sh "$w/evidence/identity/check-joint-time.sh"
sh "$w/evidence/identity/check-pass-join.sh"
cmp "$LEAN_PATH/pass-join.txt" "$n/pass-join.txt"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
(cd "$d"; "$p" -m unittest test_specialists test_group_dates test_time_role test_agreement test_hints test_attach)
"$p" "$w/scripts/beam-full/test_temporal_overlay.py" "$b" "$lab/corrected"
ln -s ../corrected "$lab/multi/corrected"
ln -s ../ledgerprobe "$lab/multi/ledgerprobe"
cp "$n/predictions/passes.csv" "$lab/"
cp "$n/predictions/full.csv" "$lab/changes.csv"
cp "$n/predictions/multi.csv" "$lab/multi/changes.csv"
"$p" "$d/specialist_extract.py" replay "$f" "$prior" "$part" "$pn" "$an" "$rn" "$gn" "$lab"
"$p" "$d/specialist_dispatch.py" "$gn" "$jn" "$lab"
"$p" "$d/specialist_join.py" replay "$f" "$prior" "$part" "$pn" "$an" "$rn" "$hints" "$att" "$prev" "$jn" "$lab"
for scope in full multi; do
  (
    if [ "$scope" = multi ]; then lab="$lab/multi"; fi
    "$p" "$d/hint_guard.py" "$part" "$prev" "$lab" "$lab/output"
    "$p" "$d/hint_duration.py" "$b" "$lab/corrected" "$lab" "$lab/output"
    "$p" "$d/role_score.py" "$b" "$hn" "$lab"
    "$p" "$d/role_ceiling.py" "$b" "$lab"
  )
done
"$p" "$d/specialist_compare.py" "$jn" "$lab"
"$p" "$d/specialist_audit.py" "$gn" "$jn" "$lab"
for scope in full multi
do
  here="$lab"
  if [ "$scope" = multi ]; then here="$lab/multi"; fi
  for x in "$n/$scope"/*.csv; do cmp "$x" "$here/output/$(basename "$x")"; done
done
for x in "$n/police"/*.csv; do cmp "$x" "$lab/police/full/output/$(basename "$x")"; done
echo "Separate passes, both BEAM views and fictional reports match."
