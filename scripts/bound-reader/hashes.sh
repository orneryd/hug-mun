#!/bin/bash
set -euo pipefail
export LC_ALL=C
(cd "$1";shasum -a 256 *.json)|shasum -a 256|sed 's/  -$/  dependencies/'
cd "$2"
shasum -a 256 native.jsonl controls.json fragments.json domains.json views.json *.csv
for name in bound more;do shasum -a 256 "$name"/*.json|shasum -a 256|sed "s/  -$/  $name/";done
