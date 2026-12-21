#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
for d in input typed; do
    (cd "$d"; shasum -a 256 *.json) | shasum -a 256 | sed "s/  -$/  $d-files/"
done
shasum -a 256 snapshots.json plans.json native.jsonl choices.jsonl pages.jsonl returned.jsonl domains.json views.json examples.json *.csv
