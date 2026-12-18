#!/bin/bash
# Rebuild two temporary NornicDB instances with previously frozen model outputs.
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
sub="$s/temporal-subjects-v1"
prev="$s/temporal-independent-v1"
b="$s/beam-full-2026-12-17"
ref="$w/notes/ai-generated/temporal-lifecycle"
archive="$w/notes/ai-generated/temporal-frames"
n="$lab/output"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir "$n" "$LEAN_PATH"
cp "$archive"/predictions/*.csv "$lab/"
cp "$archive"/{examples,date-examples,expectations}.json "$n/"
sh "$w/evidence/identity/check-shared-frame.sh"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
(cd "$d";SUBJECT_LAB="$lab" FRAME_LAB="$lab" "$p" -m unittest test_shared_frame test_subject_index test_lifecycle test_compound_actions)
"$p" "$d/frame_trial.py" "$prior" "$ref" "$prev" "$sub" "$lab"
"$p" "$d/frame_trial.py" "$prior" "$ref" "$prev" "$sub" "$lab" "$n"
"$p" "$d/frame_score.py" "$b" "$old" "$prev" "$lab" "$n"
"$p" "$d/frame_expect.py" grade "$n" "$lab"
"$p" "$d/frame_examples.py" grade "$n" "$lab"
"$p" "$d/frame_dates.py" grade "$prior" "$ref" "$prev" "$n" "$lab"
"$p" "$d/frame_years.py" "$prior" "$ref" "$prev" "$n" "$lab"
cp "$lab/gate.csv" "$n/"
cp "$LEAN_PATH"/{date-precision,shared-frame}.txt "$n/"
for x in "$archive"/*.csv "$archive"/*.txt
do
  cmp "$x" "$n/$(basename "$x")"
done
echo "Replay matched all tables and theorem inventories."
