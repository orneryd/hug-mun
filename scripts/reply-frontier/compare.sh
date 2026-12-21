#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 x=$4 out=$5 py=$6
source "$d/../reply-paths/env.sh"
export PYTHONPATH="$d/../exchange-reserve:$PYTHONPATH"
ln -s "$x/walks" "$out/walks"
(cd "$d"; "$py" -m unittest test_protect test_reserve)
"$py" "$d/frontier.py" "$s" "$x" "$out"
(cd "$out"; export LC_ALL=C; shasum -a 256 depth/*.npz >sealed.sha)
"$py" "$d/fiction.py" "$s" "$t" "$w" "$x" "$out"
"$py" "$d/score_frontier.py" "$s" "$x" "$out"
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
