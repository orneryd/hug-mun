#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.csv incidents.json budgets.json bounded/*.csv bounded/budgets.json
for d in reads seeds;do
 shasum -a 256 "$d"/*.json|shasum -a 256|sed "s/  -$/  $d/"
done
