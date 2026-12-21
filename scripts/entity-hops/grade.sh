#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" grade_hops.py "$1" "$3"
