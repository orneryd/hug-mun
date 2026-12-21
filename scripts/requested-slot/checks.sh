#!/bin/bash
source "$(dirname "$0")/env.sh"
"$1" parse_controls.py "$3"
SLOT_PARSES="$3" "$2" -m unittest -v test_slot
