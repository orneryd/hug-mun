#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 x=$4 z=$5 u=$6 out=$7 py=$8
source "$d/env.sh"
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$d/police_cover.py" "$s" "$t" "$w" "$x" "$z" "$u" "$out"
"$py" "$d/compare_cover.py" "$s" "$u" "$out"
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
