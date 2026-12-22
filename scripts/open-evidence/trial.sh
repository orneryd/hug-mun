#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 prior=$3 timelines=$4 facets=$5 joint=$6 w=$7 out=$8 py=$9
mkdir "$out"
bash "$joint_dir/verify.sh" "$joint/trial"
bash "$facet_dir/verify.sh" "$facets/trial"
bash "$facet_dir/../entity-timelines/verify.sh" "$timelines"
bash "$front/../exchange-reserve/verify.sh" "$x"
bash "$front/../question-event/verify.sh" "$prior"
"$py" "$open_dir/retrieve_open.py" "$s" "$x" "$prior" "$timelines" "$facets" "$joint" "$out"
"$py" "$open_dir/fiction_open.py" "$s" "$x" "$timelines" "$joint" "$w" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 rows/*.npz incidents.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$open_dir/grade_open.py" "$s" "$joint" "$out"
