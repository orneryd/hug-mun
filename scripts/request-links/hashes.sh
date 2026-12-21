#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.csv incidents.json
for kind in proposals links pages;do
  shasum -a 256 "$kind"/*.json | shasum -a 256 | sed "s/  -$/  $kind/"
done
