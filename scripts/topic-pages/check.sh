#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" grade_topics.py "$1" "$3" "$5" "$4"
"$2" check_topics.py ../../notes/ai-generated/evidence-stop "$4" "$5"
