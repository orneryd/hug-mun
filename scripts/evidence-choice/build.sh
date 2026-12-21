#!/bin/bash
set -eu
cd "$(dirname "$0")"
u=$1
mkdir -p "$u/build"
cp catalog_test.go.txt "$u/build/catalog_test.go"
cp ../evidence-hold/graph.go "$u/build/"
cd ../../evidence
export GOWORK=off
flags=(-mod=readonly -modfile="$2" -tags noui,nolocalllm)
go vet "${flags[@]}" "$u"/build/*.go
go test "${flags[@]}" -c -o "$u/catalog" "$u"/build/*.go
go test -race "${flags[@]}" -c -o "$u/race" "$u"/build/*.go
