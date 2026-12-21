#!/bin/bash
set -euo pipefail
export LC_ALL=C
(cd "$1"
for d in groups returned;do shasum -a 256 "$d"/*.json | shasum -a 256 | sed "s/  -$/  $d/";done)
cd "$2"
shasum -a 256 *.csv fiction/*.csv fiction/*.json
for d in orders extended continued;do shasum -a 256 "$d"/*|shasum -a 256|sed "s/  -$/  $d/";done
