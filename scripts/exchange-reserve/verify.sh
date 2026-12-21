#!/bin/bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
ref="$dir/../../notes/ai-generated/exchange-reserve"
for f in "$ref"/*.csv; do
    cmp "$f" "$1/${f##*/}"
done
cmp "$ref/relative/paired.csv" "$1/relative/paired.csv"
cd "$1"
export LC_ALL=C
shasum -a 256 -c sealed.sha >/dev/null
(
    shasum -a 256 sealed.sha
    for folder in admitted streams walks; do
        shasum -a 256 "$folder"/*.json | shasum -a 256 | sed "s@  -\$@  $folder/@"
    done
) | diff - "$ref/selection.sha256"
