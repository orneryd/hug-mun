#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.csv incidents.json
for d in pages tail; do
  if [[ -d "$d" ]]; then
    shasum -a 256 "$d"/*.json | shasum -a 256 | sed "s/  -$/  $d/"
  fi
done
