#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
source "$d/../reply-paths/env.sh"
"$4" "$d/ceiling.py" "$1" "$2" "$3"
