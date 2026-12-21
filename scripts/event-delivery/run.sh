#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../source-cursor/hashes.sh "$4" | diff - ../../notes/ai-generated/reply-spans/hashes.txt
bash ../value-owner/hashes.sh "$3" | diff - ../../notes/ai-generated/value-owner/split/hashes.txt
bash ../request-links/hashes.sh "$5" | diff - ../../notes/ai-generated/request-links/extension/hashes.txt
bash ../action-rows/hashes.sh "$1/action-rows-v1/replay" | diff - ../../notes/ai-generated/action-rows/hashes.txt
bash ../field-observations/hashes.sh "$1/field-observations-v1/final" | diff - ../../notes/ai-generated/field-observations/hashes.txt
"$2" choose.py "$1" "$3" "$4" "$5" "$6"
bash grade.sh "$1" "$2" "$3" "$6"
bash ../source-cursor/hashes.sh "$6"
