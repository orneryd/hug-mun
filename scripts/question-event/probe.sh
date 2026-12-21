#!/bin/bash
source "$(dirname "$0")/env.sh"
(cd "$2";shasum -a 256 -c sealed.sha >/dev/null)
"$3" "$d/funnel.py" "$1" "$2"
"$1/event-equivalence-v1/parse-env/bin/python" "$d/parse_pairs.py" "$2"
"$3" "$d/pair_probe.py" "$2"
