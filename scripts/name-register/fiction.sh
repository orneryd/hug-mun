#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 graph=$3 out=$4
bash ../mention-units/fiction.sh "$s" "$py" "$s/mention-units-v1" "$out"
"$py" place_probe.py "$graph" "$out"
