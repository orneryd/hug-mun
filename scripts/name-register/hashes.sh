#!/bin/bash
set -euo pipefail
export LC_ALL=C
(cd "$1"
shasum -a 256 fiction-input.json
for d in recognized projected;do shasum -a 256 "$d"/*.json|shasum -a 256|sed "s/  -$/  $d/";done)
cd "$2"
shasum -a 256 *.csv *.json
for d in orders episodes;do shasum -a 256 "$d"/*|shasum -a 256|sed "s/  -$/  $d/";done
