#!/bin/bash
source "$(dirname "$0")/env.sh"
bash run.sh "$@"
"$2" grade_follow.py "$1" "$3" "$4"
