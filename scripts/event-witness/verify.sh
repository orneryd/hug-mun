#!/bin/bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
ref="$dir/../../notes/ai-generated/event-witness"
cd "$1"
for f in "$ref"/*.csv; do
    cmp "$f" "${f##*/}"
done
cmp "$ref/relative/paired.csv" relative/paired.csv
shasum -a 256 -c ledger.sha >/dev/null
shasum -a 256 -c sealed.sha >/dev/null
shasum -a 256 -c "$ref/selection.sha256"
