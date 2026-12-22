#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$binding_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_early
bash "$early_dir/proof.sh" "$2"
