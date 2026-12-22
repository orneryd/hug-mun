#!/bin/bash
source "$(dirname "$0")/env.sh"
"$9" "$combined_dir/report_merge.py" "$1" "$2" "$3" "$4" "$5" "$6" "$7" "$8"
