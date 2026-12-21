#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 x=$4 z=$5 out=$6 py=$7
source "$d/../reply-paths/env.sh"
export PYTHONPATH="$d:$d/../reply-frontier:$d/../exchange-reserve:$PYTHONPATH"
(cd "$out"; shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$d/report_gain.py" "$s" "$t" "$w" "$x" "$z" "$out"
"$py" "$d/compare_gain.py" "$s" "$z" "$out"
(cd "$out"; shasum -a 256 -c sealed.sha >/dev/null)
