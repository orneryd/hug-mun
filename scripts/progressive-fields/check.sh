#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$volume_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_progressive
bash "$progressive_dir/proof.sh" "$2"
