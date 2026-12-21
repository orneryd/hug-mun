#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../value-owner/hashes.sh "$3" | diff - ../../notes/ai-generated/value-owner/split/hashes.txt
bash ../evidence-stop/hashes.sh "$4" | diff - ../../notes/ai-generated/evidence-stop/hashes.txt
"$2" topics.py "$1" "$3" "$4" "$5"
