#!/bin/bash
source "$(dirname "$0")/env.sh"
(cd "$3";shasum -a 256 -c sealed.sha >/dev/null)
"$4" "$combined_dir/score_merge.py" "$1" "$2" "$3"
