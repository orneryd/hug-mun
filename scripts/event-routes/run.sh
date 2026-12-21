#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 parse=$3 prior=$4 out=$5
for branch in main follow;do
  target=../../notes/ai-generated/event-review
  if [[ "$branch" == follow ]];then target="$target/follow";fi
  bash ../event-review/hashes.sh "$prior/$branch" | diff - "$target/hashes.txt"
done
bash ../action-rows/hashes.sh "$s/action-rows-v1/replay" | diff - ../../notes/ai-generated/action-rows/hashes.txt
bash ../source-cursor/hashes.sh "$s/event-delivery-v1/warning" | diff - ../../notes/ai-generated/event-delivery/follow/hashes.txt
mkdir "$out"
PYTHONPATH=../action-rows "$parse" fictional_parse.py ../../notes/ai-generated/temporal-agreement/reports.csv "$out/fiction.json"
"$py" select_routes.py "$s" "$prior" "$out"
"$py" fiction_routes.py "$s" "$prior" "$out/fiction.json" "$out"
"$py" grade_routes.py "$s" "$prior" "$out"
bash hashes.sh "$out"
