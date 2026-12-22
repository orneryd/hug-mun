#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 t=$2 w=$3 x=$4 z=$5 prior=$6 last=$7 src=$8 out=$9 py=${10}
mkdir "$out"
(cd "$src"; shasum -a 256 -c frames.sha >/dev/null)
(cd "$src";shasum -a 256 -c gate.sha >/dev/null;cp gate/*.csv "$out/")
bash "$front/../evidence-owner/check.sh" "$py"
"$py" -m unittest test_reader test_frontier
for pair in "exchange-reserve:$x" "reply-frontier:$z" "question-event:$prior";do
    bash "$front/../${pair%%:*}/verify.sh" "${pair#*:}"
done
bash "$erg_dir/verify.sh" "$last/trial" "$last"
ln -s "$x/walks" "$out/walks"
"$py" "$front/reply_event_lists.py" "$s" "$t" "$w" "$x" "$z" "$prior" "$last/trial" "$src" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 depth/*.npz audit.json incidents.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$front/grade_event_lists.py" "$s" "$prior" "$out"
"$py" "$front/check_delivery.py" "$s" "$out"
