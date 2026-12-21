#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" topic_reports.py "$3" "$5"
"$2" grade_topics.py "$1" "$4" "$5"
