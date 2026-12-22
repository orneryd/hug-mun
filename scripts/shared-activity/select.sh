#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 t=$3 b=$4 e=$5 native=$6 out=$7 py=$8
mkdir "$out"
bash "$completion_dir/verify.sh" "$e/trial"
bash "$progressive_dir/verify.sh" "$b/trial"
bash "$activity_dir/../entity-timelines/verify.sh" "$t"
(cd "$native"; shasum -a 256 -c native.sha >/dev/null)
"$py" "$activity_dir/activity_reports.py" "$x" "$9" "$b" "$e" "$native" "$out"
"$py" "$activity_dir/read_activity.py" "$s" "$x" "$t" "$b" "$e" "$native" "$out"
(cd "$out"; export LC_ALL=C; shasum -a 256 reads/*.json incidents.json pairs.json >sealed.sha; shasum -a 256 -c sealed.sha >/dev/null)
