#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
(cd calendar;shasum -a 256 *.json) | shasum -a 256 | sed 's/  -$/  calendar-files/'
shasum -a 256 *.csv *.jsonl domains.json views.json
