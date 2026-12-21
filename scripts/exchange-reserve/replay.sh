#!/bin/bash
# Use a new absolute output path with the frozen input studies.
set -euo pipefail
umask 077
s=$1 t=$2 w=$3 db=$4 out=$5 py=$6
dir=$(cd "$(dirname "$0")" && pwd)
mkdir "$out"
bash "$dir/proof.sh" "$out/lean"
bash "$dir/graph.sh" "$w" "$out" "$db" "$py"
bash "$dir/compare.sh" "$s" "$t" "$w" "$out" "$py"
bash "$dir/verify.sh" "$out"
