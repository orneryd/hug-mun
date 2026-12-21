#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../requested-slot/check.sh "$1"
prior="$1/entity-hops-v1/combined"
mkdir "$3"
ln -s "$prior/input" "$prior/groups" "$prior/returned" "$prior/snapshots.json" "$3/"
cp "$prior/run.mod" "$prior/run.sum" "$3/"
"$2" ownership.py "$1" "$3" "${4:-base}"
