#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1
out=$2
py=$3
"$py" exchange_reads.py "$s" "$PWD/../../notes/ai-generated" "$out"
"$py" exchange_score.py "$s" "$out"
