#!/bin/bash
source "$(dirname "$0")/env.sh"
bash "$erg_dir/../evidence-owner/verify.sh" "$3"
"$5" "$erg_dir/units.py" "$1" "$2" "$3" "$4"
