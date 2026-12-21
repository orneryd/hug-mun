#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
source "$d/../reply-paths/env.sh"
(cd "$2";shasum -a 256 -c sealed.sha >/dev/null)
"$3" "$d/paired_caps.py" "$1" "$2"
