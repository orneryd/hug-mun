#!/bin/bash
source "$(dirname "$0")/env.sh"
bash check.sh "$1"
"$2" select_claims.py "$1" "$3"
