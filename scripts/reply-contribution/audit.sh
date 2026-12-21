#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
source "$d/../reply-paths/env.sh"
export PYTHONPATH="$d:$d/../reply-frontier:$d/../exchange-reserve:$PYTHONPATH"
"$4" "$d/audit_gain.py" "$1" "$2" "$3"
