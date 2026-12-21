#!/bin/bash
set -euo pipefail
umask 077
export GOMAXPROCS=3 GOWORK=off PYTHONDONTWRITEBYTECODE=1
s=${1:?private scratch}
out=${2:?completed run folder}
cd "$(dirname "$0")"
code=$PWD
source ../evidence-hold/paths.sh
cd "$code"
python3 replies.py "$s" "$out"
cp replies_test.go "$out/build/"
cd ../../evidence
TRIAL_DIR="$out" go test -count=1 -mod=readonly -modfile="$out/run.mod" -tags noui,nolocalllm -run 'TestReplyLinks|TestReciprocal' -v "$out"/build/*.go
cd "$code"
python3 reply_score.py "$s" "$out"
cmp "$notes/claim-anchors/replies.csv" "$out/replies.csv"
