#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.csv incidents.json
for dir in pages ../native/queries ../native/walks; do
  shasum -a 256 "$dir"/*.json | shasum -a 256 | sed "s|  -$|  $dir|"
done
