#!/bin/bash
source "$(dirname "$0")/env.sh"
out=$1 py=$2 sp=$3
mkdir "$out"
"$py" "$binding_dir/make_cases.py" "$out"
"$sp" "$erg_dir/spacy_rows.py" "$out"
"$py" "$binding_dir/panel.py" "$out"
cat "$out/panel.csv"
