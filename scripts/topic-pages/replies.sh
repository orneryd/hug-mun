#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" reallocate.py "$1" "$3" "$4" "$5" "$6"
