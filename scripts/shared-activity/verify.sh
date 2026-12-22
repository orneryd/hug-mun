#!/bin/bash
set -euo pipefail
ref=$(cd "$(dirname "$0")/../../notes/ai-generated/shared-activity" && pwd)
(cd "$1";shasum -a 256 -c native.sha >/dev/null;shasum -a 256 -c "$ref/native.sha256")
cd "$2"
for f in "$ref"/*.csv;do cmp "$f" "${f##*/}";done
shasum -a 256 -c sealed.sha >/dev/null
shasum -a 256 -c "$ref/selection.sha256"
