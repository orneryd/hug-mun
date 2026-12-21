#!/bin/bash
# Run the original two graders against frozen responses in a fresh output directory.
source "$(dirname "$0")/env.sh"
mkdir "$4"
ln -s "$5/results" "$4/results"
"$2" ../source-cursor/grade_cursor.py "$1" "$4"
"$2" ../source-cursor/incident_cursor.py "$3" "$4"
bash ../source-cursor/hashes.sh "$4" | diff - ../../notes/ai-generated/source-cursor/hashes.txt
