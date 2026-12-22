#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
out=$1
mkdir -p "$out/host"
cd "$dir/../../evidence"
for f in heimdall-assistant/*.go;do case "$f" in *_test.go) continue;;esac;cp "$f" "$out/host/";done
cp "$dir/host.go.txt" "$out/host/main.go"
cp "$dir/observe.go.txt" "$out/host/observe.go"
cp "$dir/pages.go.txt" "$out/host/pages.go"
cp "$dir/delivery.go.txt" "$out/host/delivery.go"
cp "$dir/query.go.txt" "$out/host/query.go"
export GOWORK=off GOMAXPROCS=3
go build -mod=readonly -modfile="$2/run.mod" -tags noui,nolocalllm,hugmunlive -o "$out/saga" "$out"/host/*.go
