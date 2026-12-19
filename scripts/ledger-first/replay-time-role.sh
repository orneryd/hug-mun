#!/bin/bash
# No inference. Replay stored pointers against the frozen private study inputs.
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
n="$w/notes/ai-generated/temporal-roles"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
unset PYTHONOPTIMIZE ALLOW_LUNA
mkdir "$lab/output" "$LEAN_PATH"
cp "$n"/predictions/*.csv "$lab/"
sh "$w/evidence/identity/check-optional-hints.sh"
sh "$w/evidence/identity/check-time-role.sh"
cp "$LEAN_PATH/time-role.txt" "$lab/output/"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
(cd "$d"; "$p" -m unittest test_time_role test_hints test_attach)
"$p" "$d/role_epochs.py" "$lab"
"$p" "$d/role_panel.py" replay "$f" "$prior" "$part" "$pn" "$an" "$n" "$hints" "$att" "$prev" "$lab"
"$p" "$d/hint_guard.py" "$part" "$prev" "$lab" "$lab/output"
"$p" "$w/scripts/beam-full/test_temporal_overlay.py" "$b" "$lab/corrected"
"$p" "$d/hint_duration.py" "$b" "$lab/corrected" "$lab" "$lab/output"
"$p" "$d/role_score.py" "$b" "$hn" "$lab"
"$p" "$d/role_clauses.py" "$f" "$prior" "$part" "$pn" "$an" "$n" "$lab"
"$p" "$d/role_ceiling.py" "$b" "$lab"
for x in "$lab/output"/*
do
  cmp "$x" "$n/$(basename "$x")"
done
echo "Replayed time roles, panel, history and diagnostics match."
