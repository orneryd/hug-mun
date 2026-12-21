#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" inventory.py "$1" "$3"
"$2" grade_claims.py "$1" "$3"
