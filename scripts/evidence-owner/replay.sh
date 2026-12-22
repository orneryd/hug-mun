#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 t=$2 w=$3 x=$4 z=$5 prior=$6 out=$7 py=$8
mkdir "$out"
bash "$here/proof.sh" "$out/lean"
bash "$here/select.sh" "$s" "$x" "$z" "$prior" "$out" "$py"
bash "$here/police.sh" "$s" "$t" "$w" "$x" "$z" "$prior" "$out" "$py"
bash "$here/score.sh" "$s" "$prior" "$out" "$py"
bash "$here/audit.sh" "$s" "$x" "$out" "$py"
bash "$here/verify.sh" "$out"
