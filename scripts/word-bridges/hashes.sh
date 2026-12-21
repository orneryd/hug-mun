#!/bin/bash
set -euo pipefail
export LC_ALL=C
(cd "$1"
for folder in pairs stage projected;do shasum -a 256 "$folder"/*.json|shasum -a 256|sed "s/  -$/  $folder/";done)
(cd "$2"
shasum -a 256 *.csv *.json
shasum -a 256 orders/*|shasum -a 256|sed 's/  -$/  orders/')
cd "$3"
shasum -a 256 baseline/* contrast/* transfer.csv resume.csv
