#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
source "$d/env.sh"
(cd "$3";shasum -a 256 -c sealed.sha >/dev/null)
"$4" "$d/audit.py" "$1" "$2" "$3"
