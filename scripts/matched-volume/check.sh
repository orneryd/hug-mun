#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$subject_clocks_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_volume
bash "$volume_dir/proof.sh" "$2"
