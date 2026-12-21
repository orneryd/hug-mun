#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 z=$3 u=$4 prior=$5 out=$6 py=$7
bash "$d/check.sh" "$py"
for pair in "exchange-reserve:$x" "reply-frontier:$z" "reply-assertions:$u" "event-witness:$prior"; do
    bash "$d/../${pair%%:*}/verify.sh" "${pair#*:}"
done
ln -s "$x/walks" "$out/walks"
"$py" "$d/select_event.py" "$s" "$x" "$z" "$u" "$prior" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 questions.json depth/*.npz >sealed.sha)
