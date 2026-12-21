#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 py=$2 out=$3
base=$s/name-register-v1
mkdir "$out/fiction"
bash ../name-register/fiction.sh "$s" "$py" "$base/full" "$out/fiction"
for f in locations.json fragments.json joint.json;do cmp "$base/replay/$f" "$out/fiction/$f";done
"$py" fill_positions.py "$out/fiction"
