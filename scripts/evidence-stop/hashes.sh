#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")"
bash ../source-cursor/hashes.sh "$1"
cd "$1"
shasum -a 256 traces/*.json | shasum -a 256 | sed 's/  -$/  traces/'
