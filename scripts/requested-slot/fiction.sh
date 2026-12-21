#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../distinct-evidence/fiction.sh "$@"
cmp "$3/fiction/provenance.csv" ../../notes/ai-generated/distinct-evidence/provenance.csv
"$2" report_slot.py "$3"
