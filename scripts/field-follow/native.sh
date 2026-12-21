#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../value-owner/full.sh "$1" "$2" "$3" "$4" "$5" split
bash ../value-owner/hashes.sh "$4" | diff - ../../notes/ai-generated/value-owner/split/hashes.txt
