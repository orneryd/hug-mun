#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 x=$4 z=$5 u=$6 prior=$7 out=$8 py=$9
mkdir "$out"
bash "$d/admit.sh" "$s" "$x" "$out" "$py"
bash "$d/proof.sh" "$out/lean"
bash "$d/select.sh" "$s" "$x" "$z" "$u" "$prior" "$out" "$out" "$py"
bash "$d/grade.sh" "$s" "$t" "$w" "$x" "$z" "$u" "$prior" "$out" "$out" "$py"
bash "$d/verify.sh" "$out"
