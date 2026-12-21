#!/bin/bash
# Run the matched selectors against checked native pair streams and guided walks.
set -euo pipefail
umask 077
dir=$(cd "$(dirname "$0")" && pwd)
s=$1 t=$2 w=$3 out=$4 py=$5
diff -qr "$w/walks" "$out/walks"
source "$dir/../reply-paths/env.sh"
(cd "$dir"; "$py" -m unittest -v test_reserve)
"$py" "$dir/selection.py" "$s" "$w" "$out"
(cd "$out"; export LC_ALL=C; shasum -a 256 depth/*.npz > sealed.sha)
"$py" "$dir/incident.py" "$s" "$t" "$w" "$out"
"$py" "$dir/score_exchange.py" "$s" "$w" "$out"
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$dir/diagnostic.py" "$s" "$out"
