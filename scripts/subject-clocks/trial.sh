#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 prior=$3 timelines=$4 previous=$5 w=$6 out=$7 py=$8
mkdir "$out"
bash "$event_bridge_dir/verify.sh" "$previous/trial"
bash "$facet_dir/../entity-timelines/verify.sh" "$timelines"
bash "$front/../exchange-reserve/verify.sh" "$x"
bash "$front/../question-event/verify.sh" "$prior"
"$py" "$subject_clocks_dir/select_clocks.py" "$s" "$x" "$prior" "$timelines" "$previous" "$out"
"$py" "$subject_clocks_dir/fiction_clocks.py" "$s" "$previous" "$w" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 rows/*.npz incidents.json pairs.json spans.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$subject_clocks_dir/grade_clocks.py" "$s" "$previous" "$out"
