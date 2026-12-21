#!/bin/bash
# Frozen scratch, Python, native, sealed additional reads, fresh continuation output.
source "$(dirname "$0")/env.sh"
bash ../source-cursor/hashes.sh "$4" | diff - ../../notes/ai-generated/reply-spans/extra/hashes.txt
"$2" pool_read.py "$1" "$3" "$4" "$5"
bash ../source-cursor/hashes.sh "$5"
