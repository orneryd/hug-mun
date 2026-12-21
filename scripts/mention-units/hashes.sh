#!/bin/bash
set -euo pipefail
export LC_ALL=C
(cd "$1"
shasum -a 256 syntax.jsonl sentences.json fiction-input.json
for folder in units projected;do shasum -a 256 "$folder"/*.json|shasum -a 256|sed "s/  -$/  $folder/";done)
cd "$2"
shasum -a 256 *.csv *.json
shasum -a 256 pages/*.json|shasum -a 256|sed 's/  -$/  pages/'
