#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 x=$2 z=$3 out=$4 py=$5
source "$d/../reply-paths/env.sh"
export PYTHONPATH="$d:$d/../reply-frontier:$d/../exchange-reserve:$PYTHONPATH"
(cd "$d"; "$py" -m unittest test_contribution test_protect test_reserve)
ln -s "$x/walks" "$out/walks"
"$py" "$d/increment.py" "$s" "$x" "$z" "$out"
(cd "$out"; export LC_ALL=C; shasum -a 256 depth/*.npz >sealed.sha)
