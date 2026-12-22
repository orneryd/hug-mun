#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$here/check.sh" "$1"
cd "$combined_dir"
"$1" -m unittest test_merge_reader
