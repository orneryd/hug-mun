#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.csv control/{examples,colors}.json control/{swaps,vehicles,reports}.csv
for d in attachments bindings ranked diverse; do
  shasum -a 256 "$d"/*.json | shasum -a 256 |sed "s/  -$/  $d/"
done
