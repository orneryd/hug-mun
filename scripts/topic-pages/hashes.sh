#!/bin/bash
set -euo pipefail
export LC_ALL=C
for path in "$1" "$2"; do
  (
    cd "$path"
    shasum -a 256 *.csv incidents.json
    for kind in index pages; do
      shasum -a 256 "$kind"/*.json | shasum -a 256 | sed "s/  -$/  $kind/"
    done
  )
done
