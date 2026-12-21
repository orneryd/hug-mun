#!/bin/bash
source "$(dirname "$0")/env.sh"
"$1" -m unittest test_read
bash proof.sh "$2"
