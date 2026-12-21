#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.csv incidents.json
shasum -a 256 results/*.json | shasum -a 256 | sed 's/  -$/  results/'
