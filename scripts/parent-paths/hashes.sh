#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 native.jsonl domains.json views.json joint.json fragments.json *.csv
for name in members projected orders;do shasum -a 256 "$name"/*|shasum -a 256|sed "s/  -$/  $name/";done
