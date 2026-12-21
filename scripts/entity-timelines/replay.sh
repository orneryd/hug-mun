#!/bin/bash
# Inputs from the logical-cursor and reply-paths studies. All paths absolute.
set -euo pipefail
umask 077
s=$1 t=$2 w=$3 db=$4 out=$5 py=$6
dir=$(cd "$(dirname "$0")" && pwd)
mkdir "$out"
bash "$dir/../logical-cursor/verify.sh" "$w"
bash "$dir/proof.sh" "$out/lean"
bash "$dir/import.sh" "$s" "$w" "$out" "$py"
bash "$dir/native.sh" "$w" "$out" "$db"
bash "$dir/guided.sh" "$w" "$out"
bash "$dir/select.sh" "$s" "$w" "$out" "$py"
(
    source "$dir/../reply-paths/env.sh"
    "$py" "$dir/incident.py" "$s" "$t" "$w" "$out"
)
bash "$dir/grade.sh" "$s" "$w" "$out" "$py"
bash "$dir/verify.sh" "$out"
