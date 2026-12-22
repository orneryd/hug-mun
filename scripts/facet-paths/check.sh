#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$early_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_facets
bash "$facet_dir/proof.sh" "$2"
