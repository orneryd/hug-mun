#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 x=$4 z=$5 y=$6 out=$7 py=$8
source "$d/../reply-paths/env.sh"
export PYTHONPATH="$d:$d/../reply-contribution:$d/../reply-frontier:$d/../exchange-reserve:$PYTHONPATH"
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$d/police_peak.py" "$s" "$t" "$w" "$x" "$z" "$y" "$out"
"$py" "$d/compare_peak.py" "$s" "$y" "$out"
"$py" "$d/check_gaps.py" "$s" "$out"
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
