#!/bin/bash
source "$(dirname "$0")/env.sh"
EXAMPLES="$2/control/examples.json" "$1" -m unittest -v test_owner
