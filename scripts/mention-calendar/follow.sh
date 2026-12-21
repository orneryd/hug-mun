#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1
out=$2
py=$3
"$py" projection.py "$s" "$out"
"$py" missing.py "$s" "$out"
"$py" gaps.py "$s" "$PWD/../../notes/ai-generated" "$out"
"$py" -c 'from pathlib import Path;import sys,exchange_score;exchange_score.evaluate(Path(sys.argv[1]),Path(sys.argv[2]),"gaps.jsonl","gaps.csv")' "$s" "$out"
