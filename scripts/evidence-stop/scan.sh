#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../value-owner/hashes.sh "$3" | diff - ../../notes/ai-generated/value-owner/split/hashes.txt
bash ../source-cursor/hashes.sh "$4" | diff - ../../notes/ai-generated/reply-spans/follow/hashes.txt
"$2" stop_read.py "$1" "$3" "$4" "$5"
