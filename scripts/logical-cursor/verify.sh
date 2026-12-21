#!/bin/bash
# Compare a private replay with the published aggregate evidence.
set -euo pipefail
export LC_ALL=C
dir=$(cd "$(dirname "$0")" && pwd)
results="$dir/../../notes/ai-generated/logical-cursor"
for f in "$results"/*.csv "$results/panel_scores.json"; do
    cmp "$f" "$1/${f##*/}"
done
cd "$1"
shasum -a 256 -c sealed.sha >/dev/null
shasum -a 256 sealed.sha | diff - "$results/selection.sha256"
