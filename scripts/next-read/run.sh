#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 graph=$3 out=$4
mkdir "$out"
"$py" follow_rank.py "$s" "$graph" "$out"
