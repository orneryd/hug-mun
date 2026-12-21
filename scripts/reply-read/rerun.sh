#!/bin/bash
# Fresh replay from the same native snapshot and prior controls.
source "$(dirname "$0")/env.sh"
bash read.sh "$@"
bash ../source-cursor/hashes.sh "$4"
