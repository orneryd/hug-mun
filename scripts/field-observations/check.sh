#!/bin/bash
source "$(dirname "$0")/env.sh"
"$1" -m unittest -v test_observations
bash proof.sh "$2"
