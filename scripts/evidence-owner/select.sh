#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 z=$3 prior=$4 out=$5 py=$6
bash "$here/check.sh" "$py"
for pair in "exchange-reserve:$x" "reply-frontier:$z" "question-event:$prior";do
    bash "$here/../${pair%%:*}/verify.sh" "${pair#*:}"
done
ln -s "$x/walks" "$out/walks"
"$py" "$here/read_pairs.py" "$s" "$x" "$z" "$prior" "$out"
(cd "$out";export LC_ALL=C; shasum -a 256 depth/*.npz >sealed.sha)
