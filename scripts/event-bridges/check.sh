#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$open_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_bridges
bash "$event_bridge_dir/proof.sh" "$2"
