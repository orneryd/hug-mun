#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 base=$3 control=$4 prior=$5 out=$6
"$py" continue_paths.py "$s" "$control" "$prior" "$out"
"$py" incident_paths.py "$s" "$base" "$control" "$out" "$prior"
"$py" grade_paths.py "$s" "$out" "$prior"
(
    cd "$out"
    export LC_ALL=C
    shasum -a 256 *.csv incidents.json
    shasum -a 256 depth/*.npz | shasum -a 256 | sed 's/  -$/  depth/'
)
