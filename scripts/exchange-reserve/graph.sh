#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
w=$1 out=$2 db=$3 py=$4
bash "$dir/../logical-cursor/verify.sh" "$w"
"$py" "$dir/prepare.py" "$w" "$out"
bash "$dir/../entity-timelines/native.sh" "$out/view" "$out" "$db"
bash "$dir/../entity-timelines/guided.sh" "$w" "$out"
