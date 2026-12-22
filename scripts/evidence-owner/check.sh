#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$d/check.sh" "$1"
cd "$here"
"$1" -m unittest test_owner
