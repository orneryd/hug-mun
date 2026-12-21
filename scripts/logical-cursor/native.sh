#!/bin/bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
source "$dir/../reply-paths/env.sh"
s=$1 prior=$2 db=$3 out=$4 py=$5
umask 077
mkdir -p "$out"/{build,native}
if [[ ! -e "$out/queries" ]]; then ln -s "$prior/one/queries" "$out/queries"; fi
if [[ ! -d "$out/receipts" ]]; then "$py" "$dir/receipts.py" "$s" "$out"; fi
"$py" -c 'import csv,json,sys;json.dump({r["id"]:int(r["received"]) for r in csv.DictReader(open(sys.argv[1]))},sys.stdout)' ../../notes/ai-generated/temporal-agreement/reports.csv > "$out/ticks.json"
"$py" "$dir/panel.py" "$out" prepare
cp "$dir/native_test.go.txt" "$out/build/native_test.go"
cp "$prior/one/run.mod" "$prior/one/run.sum" "$out/"
cd ../../evidence
export TRIAL_DIR="$out" GOWORK=off GOMAXPROCS=3
go mod edit -modfile="$out/run.mod" -replace github.com/orneryd/nornicdb="$db"
flags=(-mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm)
go vet "${flags[@]}" "$out/build/native_test.go"
go test "${flags[@]}" -timeout 30m -count=1 -v "$out/build/native_test.go"
"$py" "$dir/panel.py" "$out" score
