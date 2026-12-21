#!/bin/bash
# Run in a fresh output directory with the frozen reply-paths artifacts.
set -euo pipefail
umask 077
s=$1 t=$2 db=$3 out=$4 py=$5
dir=$(cd "$(dirname "$0")" && pwd)
cd "$dir/../.."
mkdir "$out"
export LC_ALL=C GOWORK=off GOMAXPROCS=3 TRIAL_DIR="$out"
bash scripts/reply-paths/hashes.sh "$t/one" | diff - notes/ai-generated/reply-paths/hashes.txt
(
    cd "$t/c"
    shasum -a 256 *.csv incidents.json
    shasum -a 256 depth/*.npz | shasum -a 256 | sed 's/  -$/  depth/'
) | diff - notes/ai-generated/reply-paths/follow/hashes.txt
bash "$dir/native.sh" "$s" "$t" "$db" "$out" "$py"
mkdir "$out/walks"
cp scripts/reply-paths/reply_test.go scripts/evidence-hold/graph.go "$out/build/"
(
    cd evidence
    go test -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm -count=1 -timeout 30m -run '^TestSnapshots$' "$out/build/graph.go" "$out/build/reply_test.go"
)
bash "$dir/compare.sh" "$s" "$t" "$out" "$py"
