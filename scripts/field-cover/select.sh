#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 x=$2 z=$3 u=$4 out=$5 py=$6
bash "$d/../exchange-reserve/verify.sh" "$x"
bash "$d/../reply-frontier/verify.sh" "$z"
bash "$d/../reply-assertions/verify.sh" "$u"
source "$d/env.sh"
(cd "$d"; "$py" -m unittest test_cover test_local test_contribution test_protect test_reserve)
ln -s "$x/walks" "$out/walks"
"$py" "$d/collection.py" "$s" "$x" "$z" "$u" "$out"
(cd "$out"; export LC_ALL=C; shasum -a 256 depth/*.npz >sealed.sha)
