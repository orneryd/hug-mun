#!/bin/bash
# Offline replay from the archived pointer responses. No network inference.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
s=${SCRATCH_ROOT:-"$w/scratch"}
lab=${1:?Pass a new absolute directory}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab"
d="$w/scripts/ledger-first"
p=$(command -v python3)
prior="$s/temporal-assertions-v1"
old="$s/temporal-lifecycle-v1"
prev="$s/temporal-independent-v1"
b="$s/beam-full-2026-12-17"
part="$s/temporal-partials-v2"
f="$s/ledger-first-2026-12-17"
pn="$w/notes/ai-generated/temporal-partials"
n="$w/notes/ai-generated/temporal-attachments"
export PYTHONPATH="$d" LEAN_PATH="$lab/build"
mkdir "$lab/output" "$LEAN_PATH"
cp "$n"/predictions/*.csv "$lab/"
sh "$w/evidence/identity/check-date-attachment.sh"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
(cd "$d";"$p" -m unittest test_attach)
"$p" "$d/attach_select.py" replay "$f" "$prior" "$part" "$pn" "$n" "$lab" "$prev" "$lab/output"
"$p" "$d/attach_guard.py" "$part" "$prev" "$lab" "$lab/output"
"$p" "$d/attach_score.py" "$b" "$old" "$prev" "$lab" "$lab/output"
"$p" "$d/attach_audit.py" "$b" "$part" "$lab" "$lab/output"
cp "$LEAN_PATH/date-attachment.txt" "$lab/output/"
"$p" "$d/attach_sample.py" grade "$f" "$prior" "$part" "$pn" "$n" "$lab" "$lab/output"
for x in "$n"/*.csv "$n"/*.txt
do
  if [ "$(basename "$x")" = "spot-key.csv" ]; then continue; fi
  cmp "$x" "$lab/output/$(basename "$x")"
done
echo "Study tables and theorem inventory match."
