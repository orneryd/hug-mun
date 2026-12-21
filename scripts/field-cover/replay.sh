#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 x=$4 z=$5 u=$6 out=$7 py=$8
mkdir "$out"
bash "$d/proof.sh" "$out/lean"
bash "$d/select.sh" "$s" "$x" "$z" "$u" "$out" "$py"
bash "$d/grade.sh" "$@"
bash "$d/audit.sh" "$s" "$x" "$out" "$py"
bash "$d/verify.sh" "$out"
