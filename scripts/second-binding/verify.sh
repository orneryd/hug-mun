#!/bin/bash
set -euo pipefail
ref=$(cd "$(dirname "$0")/../../notes/ai-generated/second-binding" && pwd)
(cd "$2";cmp panel.csv "$ref/panel.csv";shasum -a 256 -c "$ref/panel.sha256")
cd "$1"
for file in "$ref"/*.csv;do
    if [[ "${file##*/}" != panel.csv ]];then cmp "$file" "${file##*/}";fi
done
cmp "$ref/relative/paired.csv" relative/paired.csv
shasum -a 256 -c sealed.sha >/dev/null
shasum -a 256 -c "$ref/selection.sha256"
