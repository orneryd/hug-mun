#!/bin/bash
set -euo pipefail
ref=$(cd "$(dirname "$0")/../../notes/ai-generated/event-frontier" && pwd)
cd "$1"
for file in "$ref"/*.csv;do cmp "$file" "${file##*/}";done
cmp "$ref/relative/paired.csv" relative/paired.csv
shasum -a 256 -c sealed.sha >/dev/null
shasum -a 256 -c "$ref/selection.sha256"
(cd "$2";shasum -a 256 -c gate.sha >/dev/null;shasum -a 256 -c frames.sha >/dev/null;shasum -a 256 -c "$ref/parse.sha256")
