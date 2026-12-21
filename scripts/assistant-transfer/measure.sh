#!/bin/bash
set -eu
S=$(cd "$(dirname "$0")" && pwd)
T=$(cd "$1" && pwd)
cd "$S/../../evidence/heimdall-assistant"
export GOWORK=off INPUTS="$T/inputs.json"
for arm in published residual router-8 fused; do
 cp "$S/measure.go.txt" "$T/$arm/measure_test.go"
 go test -mod=readonly -c -o "$T/bench-$arm" "$T/$arm/model.go" "$T/$arm/measure_test.go"
 MODEL="$T/$arm.json" OUTPUT="$T/op-$arm.json" "$T/bench-$arm"
done
for i in 1 2 3; do
 for arm in published residual; do
 MODEL="$T/$arm.json" /usr/bin/time -l "$T/bench-$arm" -test.run='^$' -test.bench=Select -test.benchtime=1s -test.cpuprofile="$T/$arm-$i.prof" > "$T/$arm-$i.time" 2>&1
 done
done
