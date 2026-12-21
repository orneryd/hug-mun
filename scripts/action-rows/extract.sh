#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$2"
printf '%s\n' 0 1 2 | xargs -P 3 -n 1 bash -c '"$1/event-equivalence-v1/parse-env/bin/python" extract.py "$1/claim-anchors-v1/verified/input" "$2" "$3" 3' _ "$1" "$2"
