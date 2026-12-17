#!/bin/sh
# Build the experimental variant on a disposable copy. Earlier study hashes stay valid.
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
out=${1:?Provide an absolute path for the new executable}
case "$out" in /*) ;; *) echo "Expected an absolute path" >&2; exit 2 ;; esac
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/evidence/recall"
cp "$root"/evidence/go.mod "$root"/evidence/go.sum "$tmp/evidence/"
cp "$root"/evidence/recall/*.go "$tmp/evidence/recall/"
cd "$tmp"
git apply --unidiff-zero "$root/scripts/events/keyword-pair.patch"
shasum -a256 -c "$root/scripts/events/applied.sha256"
cd evidence
export GOWORK=off
go test -tags noui,nolocalllm -mod=readonly -count=1 ./recall
go build -tags noui,nolocalllm -mod=readonly -o "$out" ./recall
