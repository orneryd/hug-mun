#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$weighted_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_joint
bash "$joint_dir/proof.sh" "$2"
