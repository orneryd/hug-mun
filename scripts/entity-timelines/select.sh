#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
s=$1 w=$2 out=$3 py=$4
source "$dir/../reply-paths/env.sh"
diff -qr "$w/walks" "$out/walks"
"$py" "$dir/entity_rank.py" "$s" "$w" "$out"
(cd "$out"; export LC_ALL=C; shasum -a 256 depth/*.npz > sealed.sha)
