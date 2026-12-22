#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 last=$2 src=$3 py=$4
(cd "$last"; shasum -a 256 -c parse.sha >/dev/null)
"$py" "$front/exchange_gate.py" "$s" "$last" "$src/gate" "$last/parse/bin/python"
"$py" "$front/review_spans.py" "$s" "$last" "$src/gate"
(cd "$src";export LC_ALL=C;find gate -type f \( -name '*.json' -o -name '*.jsonl' -o -name '*.csv' \) |sort|xargs shasum -a 256 >gate.sha)
