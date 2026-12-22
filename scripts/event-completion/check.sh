#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$progressive_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_completion
bash "$completion_dir/proof.sh" "$2"
