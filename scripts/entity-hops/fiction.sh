#!/bin/bash
source "$(dirname "$0")/env.sh"
bash ../next-read/fiction.sh "$@"
cmp "$3/fiction/offers.csv" ../../notes/ai-generated/next-read/offers.csv
"$2" reports.py "$3/fiction"
"$2" split_reports.py "$3/fiction"
