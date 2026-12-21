#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" assess_slot.py "$1" "$3"
