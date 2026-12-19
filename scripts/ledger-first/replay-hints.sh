#!/bin/bash
# Replay from numeric predictions without model calls.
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
old="$s/temporal-lifecycle-v1"
prev="$s/temporal-independent-v1"
b="$s/beam-full-2026-12-17"
att="$s/temporal-attachments-v1"
part="$s/temporal-partials-v2"
f="$s/ledger-first-2026-12-17"
pn="$w/notes/ai-generated/temporal-partials"
an="$w/notes/ai-generated/temporal-attachments"
n="$w/notes/ai-generated/temporal-hints"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir "$lab/output" "$LEAN_PATH"
cp "$n"/predictions/*.csv "$lab/"
sh "$w/evidence/identity/check-optional-hints.sh"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
(cd "$d"; "$p" -m unittest test_hints test_attach)
"$p" "$d/hint_panel.py" replay "$f" "$prior" "$part" "$pn" "$an" "$att" "$lab" "$prev" "$lab/output"
"$p" "$d/hint_guard.py" "$part" "$prev" "$lab" "$lab/output"
cmp "$n/manifest.csv" "$lab/output/manifest.csv"
"$p" "$d/hint_score.py" "$b" "$old" "$prev" "$att" "$an" "$lab" "$lab/output"
"$p" "$w/scripts/beam-full/test_temporal_overlay.py" "$b" "$lab/corrected"
"$p" "$d/hint_duration.py" "$b" "$lab/corrected" "$lab" "$lab/output"
cp "$LEAN_PATH/optional-hints.txt" "$lab/output/"
for x in "$n"/*.csv "$n"/*.txt
do
  cmp "$x" "$lab/output/$(basename "$x")"
done
echo "Study tables and theorem inventory match."
