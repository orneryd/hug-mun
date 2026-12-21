#!/bin/bash
# Scratch inputs, Python, native graph, output, prior source-cursor output.
source "$(dirname "$0")/env.sh"
bash ../value-owner/hashes.sh "$3" | diff - ../../notes/ai-generated/value-owner/split/hashes.txt
bash ../source-cursor/hashes.sh "$5" | diff - ../../notes/ai-generated/source-cursor/hashes.txt
"$2" select_reply.py "$1" "$3" "$4" "$5"
