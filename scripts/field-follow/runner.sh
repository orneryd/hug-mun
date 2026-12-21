#!/bin/bash
# Frozen scratch root, Python, verified native graph output and new private output.
source "$(dirname "$0")/env.sh"
bash ../value-owner/hashes.sh "$3" | diff - ../../notes/ai-generated/value-owner/split/hashes.txt
"$2" -m unittest -v test_follow
"$2" follow.py "$1" "$3" "$4"
"$2" grade_follow.py "$1" "$3" "$4"
"$2" coverage_gap.py "$1" "$3" "$4"
"$2" incident_follow.py "$3" "$4"
"$2" all_starts.py "$1" "$3" "$4"
"$2" allocate.py "$1" "$3" "$4"
"$2" bounded.py "$1" "$3" "$4"
