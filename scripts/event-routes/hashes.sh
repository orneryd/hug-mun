#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 *.csv incidents.json fiction.json
shasum -a 256 pages/*.json | shasum -a 256 | sed 's/  -$/  pages/'
