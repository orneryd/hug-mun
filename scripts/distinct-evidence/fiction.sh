#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../entity-hops/fiction.sh "$@"
for f in directed partition; do cmp "$3/fiction/$f.csv" "../../notes/ai-generated/entity-hops/$f.csv";done
"$2" group_reports.py "$3/fiction"
