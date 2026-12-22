#!/bin/bash
set -euo pipefail
ref=$(cd "$(dirname "$0")/../../notes/ai-generated/facet-paths" && pwd)
cd "$1"
for file in "$ref"/*.csv; do cmp "$file" "${file##*/}"; done
cmp "$ref/relative/paired.csv" relative/paired.csv
shasum -a 256 -c sealed.sha >/dev/null
shasum -a 256 -c "$ref/selection.sha256"
(cd ..;shasum -a 256 -c "$ref/clues.sha")
