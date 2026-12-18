#!/bin/bash
# Rebuild isolated indexes from archived numeric proposals. No model service required.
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
frames="$s/temporal-frames-v1"
f="$s/ledger-first-2026-12-17"
ref="$w/notes/ai-generated/temporal-lifecycle"
archive="$w/notes/ai-generated/temporal-partials"
n="$lab/output"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir "$n" "$LEAN_PATH"
cp "$archive"/predictions/*.csv "$lab/"
sh "$w/evidence/identity/check-field-history.sh"
sh "$w/evidence/identity/check-shared-frame.sh"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
(cd "$d";FRAME_LAB="$lab" "$p" -m unittest test_field_history test_shared_frame)
"$p" "$d/field_trial.py" "$prior" "$ref" "$prev" "$frames" "$lab" "$n"
cmp "$archive/manifest.csv" "$n/manifest.csv"
"$p" "$d/field_score.py" "$b" "$old" "$prev" "$lab" "$n"
"$p" "$d/field_audit.py" "$prior" "$ref" "$prev" "$lab" "$b" "$n"
"$p" "$d/field_retain.py" "$f" "$prior" "$ref" "$prev" "$lab" "$b" "$n"
cp "$LEAN_PATH/field-history.txt" "$n/"
for x in "$archive"/*.csv "$archive"/*.txt
do
    cmp "$x" "$n/$(basename "$x")"
done
echo "Matched all study tables and theorem inventory."
