#!/bin/bash
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")" && pwd)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
"$2" "$root/spacy_rows.py" "$1"
"$3" "$root/parse_ace.py" "$1/runtime" "$1" 8 --expanded >"$1/expanded.log"
