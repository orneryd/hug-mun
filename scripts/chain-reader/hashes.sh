#!/bin/bash
set -euo pipefail
cd "$1"
export LC_ALL=C
shasum -a 256 native.jsonl views.json domains.json reports.json *.csv
shasum -a 256 chains/* | shasum -a 256 | sed 's/  -$/  chains/'
