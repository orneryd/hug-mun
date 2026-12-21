#!/bin/bash
set -euo pipefail
export LC_ALL=C
for d in "$1" "$2"; do
  (cd "$d"
   shasum -a 256 *.csv
   shasum -a 256 requests/*.json | shasum -a 256 | sed 's/  -$/  requests/'
   if [ -f fiction/slots.json ]; then shasum -a 256 fiction/slots.json; fi)
done
