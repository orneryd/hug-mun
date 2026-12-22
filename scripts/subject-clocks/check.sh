#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$event_bridge_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_subject_clocks
bash "$subject_clocks_dir/proof.sh" "$2"
