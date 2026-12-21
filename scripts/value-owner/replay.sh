#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
bash prepare.sh "$1" "$2" "$4" "${5:-base}"
bash graph.sh "$3" "$4"
bash rank.sh "$1" "$2" "$4"
bash score.sh "$1" "$2" "$4"
