#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 control=$3 base=$4 out=$5
bash ../event-routes/hashes.sh "$control" | diff - ../../notes/ai-generated/event-routes/reserve/hashes.txt
bash ../event-review/hashes.sh "$base/main" | diff - ../../notes/ai-generated/event-review/hashes.txt
"$py" select_speakers.py "$s" "$control" "$out"
"$py" reports_read.py "$s" "$base" "$out"
bash bridge.sh "$py" "$s" "$out"
"$py" score_speakers.py "$s" "$out"
bash hashes.sh "$out"
