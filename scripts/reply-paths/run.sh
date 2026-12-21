#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 db=$3 base=$4 control=$5 out=$6
bash ../event-review/hashes.sh "$base/main" | diff - ../../notes/ai-generated/event-review/hashes.txt
bash ../speaker-paths/hashes.sh "$control" | diff - ../../notes/ai-generated/speaker-paths/hashes.txt
"$py" prepare.py "$s" "$base" "$control" "$out"
bash native.sh "$db" "$base/native" "$out"
bash evaluate.sh "$s" "$py" "$base" "$control" "$out"
