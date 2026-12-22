#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$facet_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_weighted
bash "$weighted_dir/proof.sh" "$2"
