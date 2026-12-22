#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 out=$2 py=$3
(cd "$out";shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$binding_dir/opportunity.py" "$s" "$out"
