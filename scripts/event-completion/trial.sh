#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 b=$2 native=$3 x=$4 t=$5 out=$6 py=$7
mkdir -p "$out/events"
bash "$progressive_dir/verify.sh" "$b/trial"
(cd "$native";shasum -a 256 -c native.sha >/dev/null)
"$py" "$completion_dir/read_events.py" "$s" "$b" "$native" "$x" "$t" "$out"
"$py" "$completion_dir/report_events.py" "$s" "$b" "$native" "$x" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 events/*.json views.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$completion_dir/grade_events.py" "$s" "$8" "$b" "$out"
"$py" "$completion_dir/check_scopes.py" "$s" "$b" "$native" "$out"
