#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$binding_dir/../evidence-owner/check.sh" "$1"
"$1" -m unittest test_reader test_frontier test_second_binding
bash "$binding_dir/proof.sh" "$2"
