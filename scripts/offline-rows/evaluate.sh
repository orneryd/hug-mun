#!/bin/bash
set -euo pipefail
umask 077
export GOWORK=off GOMAXPROCS=4 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA ROW_REVERSE ROW_ARM
root=$(cd "$(dirname "$0")/../.." && pwd)
src="$root/scripts/offline-rows"
notes="$root/notes/ai-generated"
out=$1
scratch=$2
py=$3
old=$4
python3 "$src/run_demo.py" "$out"
mkdir "$out/reversed"
ln -s "$out/demo" "$out/reversed/demo"
ln -s "$out/model.hm" "$out/reversed/model.hm"
ROW_REVERSE=1 python3 "$src/run_demo.py" "$out/reversed"
python3 "$src/summary.py" "$out"
cmp "$out/rows.csv" "$notes/offline-rows/rows.csv"
export PYTHONPATH="$root/scripts/ledger-first"
"$py" "$src/short.py" "$scratch" "$notes" "$old" "$out"
cd "$root/evidence"
go build -tags noui,nolocalllm -mod=readonly -modfile="$out/run.mod" -o "$out/replay" "$src/replay.go"
"$out/replay" "$out/model.hm" "$out/jobs.json" "$out/answers.json"
"$py" "$src/grade.py" "$scratch" "$old" "$out"
for f in beam.csv fiction.csv decisions.csv; do cmp "$out/$f" "$notes/offline-rows/$f"; done
