#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.json *.csv
shasum -a 256 orders/*|shasum -a 256|sed "s/  -$/  orders/"
