#!/bin/bash
source "$(dirname "$0")/env.sh"
(cd "$4";shasum -a 256 -c sealed.sha >/dev/null)
"$5" "$early_dir/gaps.py" "$1" "$2" "$3" "$4"
