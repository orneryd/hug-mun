#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" grade_horizon.py "$1" "$3" "$4"
export LC_ALL=C
cd "$3"
shasum -a 256 analysis/*.csv prefix/*.csv prefix/incidents.json
shasum -a 256 horizon/*.json | shasum -a 256 | sed 's/  -$/  horizon/'
