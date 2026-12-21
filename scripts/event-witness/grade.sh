#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 x=$4 z=$5 u=$6 prior=$7 admission=$8 out=$9 py=${10}
source "$d/env.sh"
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$d/police_witness.py" "$s" "$t" "$w" "$x" "$z" "$u" "$prior" "$admission/ledger" "$out"
"$py" "$d/grade_sets.py" "$s" "$prior" "$out" "$x"
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
