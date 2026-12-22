#!/bin/bash
source "$(dirname "$0")/env.sh"
(cd "$5"; shasum -a 256 -c sealed.sha >/dev/null)
"$6" "$activity_dir/score_activity.py" "$1" "$2" "$3" "$4" "$5"
