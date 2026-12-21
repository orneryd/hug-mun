#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.csv fiction/*.json fiction/*.csv
for d in orders packed whole;do shasum -a 256 "$d"/*|shasum -a 256|sed "s/  -$/  $d/";done
