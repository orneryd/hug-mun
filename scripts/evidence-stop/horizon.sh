#!/bin/bash
source "$(dirname "$0")/env.sh"
bash hashes.sh "$3" | diff - ../../notes/ai-generated/evidence-stop/hashes.txt
"$2" horizon.py "$1" "$3" "$4"
