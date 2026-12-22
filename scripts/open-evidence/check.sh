#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$joint_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_open
bash "$open_dir/proof.sh" "$2"
