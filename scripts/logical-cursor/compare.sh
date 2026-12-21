#!/bin/bash
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
source "$dir/../reply-paths/env.sh"
s=$1 t=$2 out=$3 py=$4
diff -qr "$t/one/walks" "$out/walks"
"$py" "$dir/beam.py" "$s" "$t" "$out"
(cd "$out" && LC_ALL=C shasum -a 256 depth/*.npz > sealed.sha)
"$py" "$dir/police.py" "$s" "$t" "$out"
"$py" "$dir/score_native.py" "$s" "$t" "$out"
(cd "$out" && shasum -a 256 -c sealed.sha >/dev/null)
