#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 w=$3 db=$4 out=$5 py=$6
mkdir "$out"
bash "$activity_dir/../exchange-reserve/verify.sh" "$x"
"$py" "$activity_dir/build_activity.py" "$s" "$x" "$w" "$out"
bash "$activity_dir/check_native.sh" "$w" "$out" "$db"
