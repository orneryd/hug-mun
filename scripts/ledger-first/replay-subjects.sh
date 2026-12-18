#!/bin/bash
# Reconstruct decisions without model calls. All databases are temporary.
set -eu
umask 077
w=$(cd "$(dirname "$0")/../.." && pwd)
s=${SCRATCH_ROOT:-"$w/scratch"}
lab=${1:?Supply a fresh absolute output path}
case "$lab" in /*) ;; *) exit 2 ;; esac
mkdir "$lab"
d="$w/scripts/ledger-first"
p=$(command -v python3)
prior="$s/temporal-assertions-v1"
old="$s/temporal-lifecycle-v1"
prev="$s/temporal-independent-v1"
f="$s/ledger-first-2026-12-17"
b="$s/beam-full-2026-12-17"
ref="$w/notes/ai-generated/temporal-lifecycle"
archive="$w/notes/ai-generated/temporal-subjects"
n="$lab/output"
export PYTHONPATH="$d" LEAN_PATH="$lab/build" SUBJECT_LAB="$lab"
mkdir "$n" "$LEAN_PATH"
sh "$w/evidence/identity/check-subject-lookup.sh"
cmp "$LEAN_PATH/subject-lookup.txt" "$archive/subject-lookup.txt"
(cd "$w/evidence"; CC=/usr/bin/clang CXX=/usr/bin/clang++ GOWORK=off GOMAXPROCS=4 go build -tags noui,nolocalllm -mod=readonly -o "$lab/ledgerprobe" ./ledgerprobe)
"$p" - "$archive" "$lab" <<'PY'
import json,sys
from pathlib import Path
from clauses import csv_rows
archive,lab=map(Path,sys.argv[1:])
for split in ("native","control"):
    rows=[{k:v for k,v in r.items() if k!="split"} for r in csv_rows(archive/"decisions.csv") if r["split"]==split]
    (lab/(split+".json")).write_text(json.dumps(rows))
PY
"$p" "$d/subject_trial.py" run "$f" "$prior" "$old" "$ref" "$prev" "$lab"
"$p" "$d/subject_trial.py" grade "$b" "$old" "$ref" "$lab" "$n"
"$p" "$d/subject_caller.py" run "$f" "$prior" "$ref" "$prev" "$lab"
"$p" "$d/subject_caller.py" grade "$b" "$lab" "$n"
(cd "$d" && "$p" -m unittest test_subject_index test_lifecycle test_compound_actions)
for x in hashes controls scores probes caller deltas
do
  cmp "$n/$x.csv" "$archive/$x.csv"
done
echo "Six tables and the proof inventory matched."
