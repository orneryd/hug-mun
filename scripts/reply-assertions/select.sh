#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 x=$2 z=$3 y=$4 out=$5 py=$6
bash "$d/../exchange-reserve/verify.sh" "$x"
bash "$d/../reply-frontier/verify.sh" "$z"
bash "$d/../reply-contribution/verify.sh" "$y"
source "$d/../reply-paths/env.sh"
export PYTHONPATH="$d:$d/../reply-contribution:$d/../reply-frontier:$d/../exchange-reserve:$PYTHONPATH"
(cd "$d"; "$py" -m unittest test_local test_contribution test_protect test_reserve)
ln -s "$x/walks" "$out/walks"
"$py" "$d/pick.py" "$s" "$x" "$z" "$y" "$out"
(cd "$out"; export LC_ALL=C; shasum -a 256 depth/*.npz >sealed.sha)
