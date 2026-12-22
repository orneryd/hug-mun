#!/bin/bash
source "$(dirname "$0")/env.sh"
(cd "$6";shasum -a 256 -c sealed.sha >/dev/null)
"$7" "$weighted_dir/diagnose.py" "$1" "$2" "$3" "$4" "$5" "$6"
