#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 x=$4 db=$5 out=$6 py=$7
mkdir "$out"
bash "$dir/proof.sh" "$out/lean"
bash "$dir/native.sh" "$x" "$t" "$out" "$db" "$py"
bash "$dir/check.sh" "$out"
bash "$dir/compare.sh" "$s" "$t" "$w" "$x" "$out" "$py"
bash "$dir/bound.sh" "$s" "$x" "$out" "$py"
bash "$dir/verify.sh" "$out"
