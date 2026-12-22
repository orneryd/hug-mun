#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 t=$2 w=$3 x=$4 z=$5 prior=$6 timelines=$7 prev=$8 out=$9 py=${10}
mkdir "$out"
bash "$facet_dir/verify.sh" "$prev/trial"
bash "$facet_dir/../entity-timelines/verify.sh" "$timelines"
(cd "$prev";shasum -a 256 -c clues.sha)
bash "$front/../exchange-reserve/verify.sh" "$x"
bash "$front/../reply-frontier/verify.sh" "$z"
bash "$front/../question-event/verify.sh" "$prior"
ln -s "$x/walks" "$out/walks"
"$py" "$weighted_dir/select_weighted.py" "$s" "$t" "$w" "$x" "$z" "$prior" "$timelines" "$prev" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 depth/*.npz trace.json incidents.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$weighted_dir/score_weighted.py" "$s" "$prev" "$out"
