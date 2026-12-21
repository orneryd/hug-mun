#!/bin/bash
source "$(dirname "$0")/env.sh"
s=${1:?absolute private scratch}
db=${2:?absolute integration path}
out=${3:?new private output directory}
py=${4:?absolute Python executable}
prior=$s/claim-anchors-v1/verified
notes=$PWD/../../notes/ai-generated
"$py" -m unittest test_rows
mkdir "$out"
"$py" intake.py "$prior" "$out"
bash native.sh "$db" "$prior" "$out"
"$py" select_rows.py "$out"
"$py" police_rows.py "$s" "$out"
bash views.sh "$out"
"$py" pages.py "$out"
"$py" results.py "$out" "$notes"
"$py" score.py "$s" "$out"
