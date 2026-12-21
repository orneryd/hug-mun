#!/bin/bash
# Frozen scratch, Python, native, sealed initial results, fresh continuation output.
source "$(dirname "$0")/env.sh"
bash ../source-cursor/hashes.sh "$4" | diff - ../../notes/ai-generated/reply-spans/hashes.txt
"$2" extra.py "$1" "$3" "$4" "$5"
bash ../source-cursor/hashes.sh "$5"
