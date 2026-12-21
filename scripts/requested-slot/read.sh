#!/bin/bash
source "$(dirname "$0")/env.sh"
bash check.sh "$1"
"$2" read_slot.py "$1" "$3" "${4:-base}"
