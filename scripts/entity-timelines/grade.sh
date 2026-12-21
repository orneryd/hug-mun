#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
s=$1 w=$2 out=$3 py=$4
source "$dir/../reply-paths/env.sh"
(cd "$out"; shasum -a 256 -c sealed.sha > /dev/null)
"$py" "$dir/score.py" "$s" "$w" "$out"
"$py" "$dir/reach.py" "$s" "$out"
