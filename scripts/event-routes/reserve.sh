#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 prior=$3 control=$4 out=$5
bash hashes.sh "$control" | diff - ../../notes/ai-generated/event-routes/cost/hashes.txt
"$py" reserve_routes.py "$s" "$prior" "$control" "$out"
cp "$control/fiction.json" "$out/fiction.json"
"$py" -c 'from pathlib import Path; import sys,grade_routes
grade_routes.run(*map(Path,sys.argv[1:]),reserve=True)' "$s" "$prior" "$out"
bash hashes.sh "$out"
