#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" bounds.py "$1" "$6" "$4" "$5" "$6/bounds.csv"
"$2" extra_read.py "$1" "$3" "$4" "$5" "$6" "$7"
"$2" score_extra.py "$1" "$7"
