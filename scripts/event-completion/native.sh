#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 w=$3 db=$4 out=$5 sp=$6
mkdir "$out"
bash "$front/../exchange-reserve/verify.sh" "$x"
"$sp" "$completion_dir/prepare_actions.py" "$s" "$x" "$w" "$out"
bash "$completion_dir/../entity-timelines/native.sh" "$w" "$out" "$db" >"$out/native.log" 2>&1
(cd "$out"; export LC_ALL=C; shasum -a 256 plans.json admitted/*.json streams/*.json >native.sha)
