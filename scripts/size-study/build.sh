#!/bin/bash
# Use a private scratch directory and the pinned module from the comparison.
set -euo pipefail
root=$(cd "$1" && pwd)
export GOWORK=off GOFLAGS="-modfile=$2"
cd "$(dirname "$0")"
cp read.go.txt "$root/read.go"
cd ../../evidence
go vet -tags noui,nolocalllm -mod=readonly "$root/read.go"
go build -tags noui,nolocalllm -mod=readonly -o "$root/read" "$root/read.go"
