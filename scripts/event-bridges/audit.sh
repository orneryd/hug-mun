#!/bin/bash
source "$(dirname "$0")/env.sh"
(cd "$2";shasum -a 256 -c sealed.sha >/dev/null)
"$3" "$event_bridge_dir/interval_audit.py" "$1" "$2"
