#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" substitute.py "$1" "$3" "$4" "$5"
"$2" evaluate_events.py "$1" "$5" --follow
"$2" omitted.py "$1" "$3" "$5"
bash ../source-cursor/hashes.sh "$5"
