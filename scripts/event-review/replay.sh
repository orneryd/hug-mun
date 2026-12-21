#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 db=$3 out=$4
n="$s/evidence-stop-v1/native"
prior="$s/event-delivery-v1/warning"
bash ../source-cursor/hashes.sh "$prior" | diff - ../../notes/ai-generated/event-delivery/follow/hashes.txt
bash ../action-rows/hashes.sh "$s/action-rows-v1/replay" | diff - ../../notes/ai-generated/action-rows/hashes.txt
"$py" prepare_walk.py "$s" "$n" "$prior" "$out/native"
bash native.sh "$db" "$n" "$out/native"
"$py" read_review.py "$s" "$prior" "$out/main" "$out/native"
"$py" review_reports.py "$n" "$prior" "$out/main" "$out/native"
"$py" complete_review.py "$s" "$n" "$prior" "$out/main" "$out/follow"
"$py" grade_review.py "$s" "$prior" "$out/main"
"$py" grade_review.py "$s" "$prior" "$out/follow" "$out/main"
"$py" -c 'from review_reports import check;from pathlib import Path;import sys;check(Path(sys.argv[1]))' "$out/follow"
for arm in main follow;do
  bash hashes.sh "$out/$arm" | tee "$out/$arm/hashes.txt"
done
