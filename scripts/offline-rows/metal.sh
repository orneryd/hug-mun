#!/bin/bash
# Reuse a built CPU output directory and its private jobs.json for the optional replay.
set -euo pipefail
umask 077
export GOWORK=off GOMAXPROCS=3 PYTHONDONTWRITEBYTECODE=1
unset ROW_REVERSE ROW_ARM OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
db=$1
cpu=$2
out=$3
src=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$src/../.." && pwd)
mkdir "$out"
export HGRN_IMAGE="$cpu/model.hm" ROW_FIXTURE="$src/events.json"
cd "$db"
tags=graphmetal,noui,nolocalllm
go test -tags "$tags" -count=1 -v -coverprofile="$out/coverage" -cpuprofile="$out/backend.pprof" -o "$out/backend.test" ./experiments/evidence/graphrows > "$out/test.log" 2>&1
grep 'GPU=true (gpu_layers=24)' "$out/test.log"
cd "$root/evidence"
flags=(-tags "$tags" -mod=readonly -modfile="$cpu/run.mod")
go build "${flags[@]}" -o "$out/demo" "$src/demo/main.go"
ln -s "$cpu/model.hm" "$out/model.hm"
cp "$src"/{ask,events.json} "$out/"
chmod +x "$out/ask"
ROW_TIMING=1 go test "${flags[@]}" -v -count=1 -run '^TestWarm$' -cpuprofile="$out/rows.pprof" -o "$out/row.test" "$src"/demo/*.go > "$out/timing.log" 2>&1
{ echo 'cycle,tokens,microseconds'; awk '/^DECODE /{print $2 "," $3 "," $4}' "$out/test.log"; } > "$out/decode.csv"
{ echo 'path,cycle,question,rows,microseconds'; awk '/^ROW /{print "metal," $2 "," $3 "," $4 "," $5}' "$out/timing.log"; } > "$out/timing.csv"
python3 "$src/run_demo.py" "$out" 2> "$out/demo.log"
mkdir "$out/reversed"
ln -s "$out/demo" "$out/reversed/demo"
ln -s "$out/model.hm" "$out/reversed/model.hm"
ROW_REVERSE=1 python3 "$src/run_demo.py" "$out/reversed" 2> "$out/reversed/demo.log"
python3 "$src/summary.py" "$out"
if [[ $# -eq 6 ]]; then
  go build "${flags[@]}" -o "$out/replay" "$src/replay.go"
  "$out/replay" "$out/model.hm" "$cpu/jobs.json" "$out/answers.json" > "$out/replay.log" 2>&1
  PYTHONPATH="$root/scripts/ledger-first" "$5" "$src/grade.py" "$4" "$6" "$out"
fi
