#!/bin/bash
source "$(dirname "$0")/env.sh"
cd "$d"
"$1" -m unittest test_witness test_cover test_local test_contribution test_protect test_reserve test_target
