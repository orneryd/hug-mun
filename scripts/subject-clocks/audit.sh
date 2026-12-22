#!/bin/bash
source "$(dirname "$0")/env.sh"
(cd "$2";shasum -a 256 -c sealed.sha >/dev/null)
"$3" "$subject_clocks_dir/clock_audit_ranges.py" "$1" "$2"
