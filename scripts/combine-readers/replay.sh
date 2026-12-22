#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 t=$2 w=$3 x=$4 z=$5 u=$6 prior=$7 out=$8 py=$9
mkdir "$out"
bash "$combined_dir/select.sh" "$s" "$x" "$z" "$prior" "$out" "$py"
bash "$combined_dir/police.sh" "$s" "$t" "$w" "$x" "$z" "$u" "$prior" "$out" "$py"
bash "$combined_dir/score.sh" "$s" "$prior" "$out" "$py"
bash "$combined_dir/audit.sh" "$s" "$x" "$out" "$py"
bash "$combined_dir/verify.sh" "$out"
