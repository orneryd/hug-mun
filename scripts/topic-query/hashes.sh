#!/bin/bash
set -euo pipefail
export LC_ALL=C
(cd "$2";shasum -a 256 *.npz) | shasum -a 256 | sed 's/  -$/  vector-files/'
cd "$1"
shasum -a 256 *.csv *.jsonl domains.json views.json
