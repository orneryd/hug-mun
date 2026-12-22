#!/bin/bash
source "$(dirname "$0")/env.sh"
"$8" "$here/report_pairs.py" "$1" "$2" "$3" "$4" "$5" "$6" "$7"
