#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 prior=$3 control=$4 out=$5
bash hashes.sh "$control" | diff - ../../notes/ai-generated/event-routes/hashes.txt
"$py" cost.py "$s" "$control" "$out"
cp "$control/fiction.json" "$out/fiction.json"
"$py" -c 'from pathlib import Path; import sys,fiction_routes,grade_routes
s,p,o=map(Path,sys.argv[1:])
fiction_routes.run(s,p,o/"fiction.json",o,priced=True)
grade_routes.run(s,p,o,priced=True)' "$s" "$prior" "$out"
bash hashes.sh "$out"
