#!/bin/bash
source "$(dirname "$0")/env.sh"
dst=$1
export SAVE_EXAMPLES=1
python3 request.py "$dst"
python3 views.py "$dst"
cp finding_test.go "$dst/build/"
cp asof.cypher "$dst/"
cd ../../evidence
export TRIAL_DIR="$dst"
go test -count=1 -timeout 5m -v -mod=readonly -modfile="$dst/run.mod" -tags noui,nolocalllm -run TestAsOfRows "$dst"/build/*.go
