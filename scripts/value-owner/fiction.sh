#!/bin/bash
source "$(dirname "$0")/env.sh"
mkdir "$3/control"
bash ../requested-slot/fiction.sh "$1" "$2" "$3/control"
cmp "$3/control/reports.csv" ../../notes/ai-generated/requested-slot/base/reports.csv
"$4" parse_examples.py "$3/control/examples.json"
"$2" colors.py "$3/control" "${5:-base}"
