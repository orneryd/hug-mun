#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../topic-pages/hashes.sh "$3" "$4" | diff - ../../notes/ai-generated/topic-pages/hashes.txt
"$2" align.py "$1" "$3" "$5"
