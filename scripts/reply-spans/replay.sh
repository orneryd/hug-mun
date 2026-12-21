#!/bin/bash
# Absolute scratch directory, Python, native graph, prior controls, fresh output.
set -euo pipefail
cd "$(dirname "$0")"
bash scan.sh "$@"
bash grade.sh "$1" "$2" "$3" "$5"
bash ../source-cursor/hashes.sh "$5"
