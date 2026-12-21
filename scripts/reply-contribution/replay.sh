#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 x=$4 z=$5 out=$6 py=$7
mkdir "$out"
bash "$d/../exchange-reserve/verify.sh" "$x"
bash "$d/../reply-frontier/verify.sh" "$z"
bash "$d/proof.sh" "$out/lean"
bash "$d/select.sh" "$s" "$x" "$z" "$out" "$py"
bash "$d/grade.sh" "$@"
bash "$d/audit.sh" "$s" "$x" "$out" "$py"
bash "$d/verify.sh" "$out"
