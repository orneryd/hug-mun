#!/bin/bash
set -euo pipefail
export LC_ALL=C
(cd "$1";for d in queries projected seeds restart;do shasum -a 256 "$d"/*.json|shasum -a 256|sed "s/  -$/  $d/";done)
cd "$2"
shasum -a 256 *.csv fiction/*.csv fiction/*.json
for c in 96 120;do
  shasum -a 256 "$c"/*.csv
  shasum -a 256 "$c"/orders/*|shasum -a 256|sed "s/  -$/  $c/"
done
