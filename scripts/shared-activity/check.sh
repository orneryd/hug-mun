#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$completion_dir/check.sh" "$1" "$2/previous"
"$1" -m unittest test_activity
bash "$activity_dir/proof.sh" "$2"
