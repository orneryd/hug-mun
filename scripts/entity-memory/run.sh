#!/bin/bash
set -euo pipefail
umask 077
unset OPENAI_API_KEY ALLOW_LUNA PYTHONOPTIMIZE
export GOWORK=off GOMAXPROCS=3
s=$1
db=$2
out=$3
cache=$4
prior="$s/claim-anchors-v1/verified"
source "$(dirname "$0")/env.sh"
mkdir "$out"
cp "$cache" "$out/police-vectors.json"
"$s/event-equivalence-v1/parse-env/bin/python" phrases.py "$prior/input" "$out/phrases.json"
python3 anchors.py "$prior" "$out"
bash graph.sh "$db" "$prior" "$out"
python3 follow.py "$s" "$notes" "$prior" "$out"
python3 outcomes.py "$s" "$out"
python3 drift.py "$s" "$prior" "$out"
python3 police.py "$s" "$out"
python3 -m unittest test_tracks test_police
for table in "$notes"/entity-memory/*.csv; do
    cmp "$table" "$out/$(basename "$table")"
done
