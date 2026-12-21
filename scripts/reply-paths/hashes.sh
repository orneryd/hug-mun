#!/bin/bash
set -euo pipefail
cd "$1"
export LC_ALL=C
shasum -a 256 *.csv incidents.json
for dir in queries walks depth;do
 shasum -a 256 "$dir"/* | shasum -a 256 | sed "s/  -$/  $dir/"
done
