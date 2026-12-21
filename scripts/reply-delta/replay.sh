#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" delta.py "$1" "$3" "$4" "$5" "$6"
"$2" grade_delta.py "$1" "$5" "$6"
