#!/bin/bash
set -euo pipefail
ref=$(cd "$(dirname "$0")/../../notes/ai-generated/progressive-fields" && pwd)
cd "$1"
for file in "$ref"/*.csv; do cmp "$file" "${file##*/}"; done
shasum -a 256 -c sealed.sha >/dev/null
shasum -a 256 -c "$ref/selection.sha256"
