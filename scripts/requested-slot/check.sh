#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../distinct-evidence/check.sh "$1"
bash ../distinct-evidence/hashes.sh "$1/distinct-evidence-v1/replay" |diff - ../../notes/ai-generated/distinct-evidence/hashes.txt
