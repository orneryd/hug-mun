#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 prior=$3 timelines=$4 previous=$5 w=$6 out=$7 py=$8
mkdir "$out"
bash "$subject_clocks_dir/verify.sh" "$previous/trial"
bash "$facet_dir/../entity-timelines/verify.sh" "$timelines"
bash "$front/../exchange-reserve/verify.sh" "$x"
bash "$front/../question-event/verify.sh" "$prior"
"$py" "$volume_dir/read_volume.py" "$s" "$x" "$prior" "$timelines" "$previous" "$out"
"$py" "$volume_dir/report_volume.py" "$x" "$timelines" "$previous" "$w" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 rows/*.npz incidents.json pairs.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$volume_dir/grade_volume.py" "$s" "$previous" "$out"
