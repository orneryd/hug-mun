#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" lanes.py "$1" "$3" "$4" "$5"
"$2" grade_lanes.py "$1" "$4" "$5"
"$2" excess.py "$1" "$4" "$5"
"$2" references.py "$1" "$5"
