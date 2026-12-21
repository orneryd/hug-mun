#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 base=$3 control=$4 out=$5
"$py" reply_paths.py "$s" "$control" "$out"
"$py" incident_paths.py "$s" "$base" "$control" "$out"
"$py" grade_paths.py "$s" "$out"
bash hashes.sh "$out"
