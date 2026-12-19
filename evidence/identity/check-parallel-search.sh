#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/ParallelSearch.olean" ParallelSearch.lean
lean -DwarningAsError=true ParallelSearchMain.lean
lean -DwarningAsError=true CheckParallelSearch.lean > "$LEAN_PATH/parallel-search.txt"
python3 check_proofs.py "$LEAN_PATH/parallel-search.txt" ParallelSearch ParallelSearch 8
