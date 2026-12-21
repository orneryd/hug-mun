#!/bin/bash
# Selector-only, alternating on the identical 448 inputs.
set -eu
s=$(cd "$(dirname "$0")" && pwd)
w=$(cd "$1" && pwd)
cd "$s/../../evidence/heimdall-assistant"
export GOWORK=off INPUTS="$w/inputs.json"
for name in published retain; do
 cp "$s/../assistant-transfer/measure.go.txt" "$w/$name/measure_test.go"
 go test -c -mod=readonly -o "$w/bench-$name" "$w/$name/model.go" "$w/$name/measure_test.go"
done
for i in 1 2 3; do
 for name in published retain; do
  MODEL="$w/$name.json" /usr/bin/time -l "$w/bench-$name" -test.run='^$' -test.bench=Select -test.benchtime=1s -test.cpuprofile="$w/$name-$i.prof" > "$w/$name-$i.time" 2>&1
 done
done
